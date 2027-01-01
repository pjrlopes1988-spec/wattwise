"""Cliente do Intervals.icu (D-074): só as três chamadas que a Wattwise usa, todas de leitura.

- GET /api/v1/athletes                          atletas que o treinador treina ou segue
- GET /api/v1/athlete/{id}/activities           lista de atividades entre duas datas
- GET /api/v1/activity/{id}/file                ficheiro original (FIT; pode vir comprimido em gzip)
- GET /api/v1/athlete/{id}                      perfil (só se copiam nome, sexo, nascimento, peso, FTP e FC)
- GET /api/v1/athlete/{id}/wellness             bem-estar por dia: só as medições hrv (rMSSD), restingHR e
                                                sleepSecs (D-076); as escalas subjetivas não se copiam
- GET /api/v1/athlete/{id}/wellness/{dia}       só na 1.ª ligação: Condição e Fadiga (ctl/atl) da véspera do
                                                primeiro dia importado, para o cálculo não começar em zero

Autenticação, dois modos:
- atleta (D-080): token OAuth do próprio atleta ("Authorization: Bearer …"); nas chamadas usa-se o atleta "0"
  (= o dono do token). Troca do código por token: POST https://intervals.icu/api/oauth/token (forum.intervals.icu/t/2759).
  Ao desligar: DELETE /api/v1/disconnect-app.
- treinador: chave do treinador por "Basic" com utilizador "API_KEY". A chave vem da variável
WATTWISE_INTERVALS_KEY; sem ela, o pedido segue sem credenciais (num ambiente em que um proxy as
acrescenta). Cada atleta tem de autorizar, no Intervals, as apps do treinador (Settings → Apps).
"""

import gzip
import os
from datetime import date
from typing import Any, Protocol

import httpx

BASE = "https://intervals.icu/api/v1"

# Tipos de atividade do Intervals que contam como ciclismo.
CICLISMO = frozenset({"Ride", "VirtualRide", "GravelRide", "MountainBikeRide", "EBikeRide", "EMountainBikeRide",
                      "TrackRide", "Velomobile", "Handcycle"})


class ErroIntervals(Exception):
    """O Intervals.icu recusou ou falhou o pedido; a mensagem é mostrável ao treinador."""


def e_ciclismo(tipo: str | None) -> bool:
    return tipo in CICLISMO


class FonteIntervals(Protocol):
    def atletas(self) -> list[dict[str, Any]]: ...
    def atividades(self, atleta_id: str, oldest: date, newest: date) -> list[dict[str, Any]]: ...
    def ficheiro(self, atividade_id: str) -> bytes: ...
    def perfil(self, atleta_id: str) -> dict[str, Any]: ...
    def forma(self, atleta_id: str, dia: date) -> dict[str, Any]: ...
    def bem_estar(self, atleta_id: str, oldest: date, newest: date) -> list[dict[str, Any]]: ...


def medicoes_do_dia(w: dict[str, Any], mapas: tuple[list[int], list[int]] | None = None) -> dict[str, float]:
    """Do registo de bem-estar do Intervals, só as medições que o motor usa (nomes da Wattwise).

    Com `mapas`, também as sensações (escala 1–4 do Intervals, 1 = melhor) passadas para a escala 1–5 do
    questionário da Wattwise, e a qualidade do sono (1–4) tal como vem (D-112)."""
    out: dict[str, float] = {}
    if mapas is not None:
        pior, humor = mapas
        for campo, nome, mapa in (("fatigue", "cansaco", pior), ("soreness", "dores", pior), ("stress", "stress", pior),
                                  ("mood", "humor", humor)):
            v = w.get(campo)
            if isinstance(v, int) and 1 <= v <= 4:
                out[nome] = mapa[v - 1]
        if isinstance(w.get("sleepQuality"), int) and 1 <= w["sleepQuality"] <= 4:
            out["sono_qualidade"] = w["sleepQuality"]
    if w.get("hrv"):
        out["rmssd"] = float(w["hrv"])
    if w.get("restingHR"):
        out["fc_repouso"] = w["restingHR"]
    if w.get("avgSleepingHR"):          # FC média durante o sono (D-090)
        out["fc_sono"] = round(float(w["avgSleepingHR"]), 1)
    if w.get("sleepSecs"):
        out["sono_h"] = round(w["sleepSecs"] / 3600, 1)
    return out


def peso_mais_recente(lista: list[dict[str, Any]]) -> tuple[date, float] | None:
    """Pesagem mais recente do bem-estar do Intervals (campo oficial `weight`). As marcadas `tempWeight`
    (provisórias) ficam de fora. O peso vai só para o perfil; não se guarda o histórico diário (D-096)."""
    pesagens = [(date.fromisoformat(str(w["id"])[:10]), float(w["weight"])) for w in lista
                if w.get("weight") and w.get("id") and not w.get("tempWeight")]
    return max(pesagens) if pesagens else None


def perfil_para_wattwise(p: dict[str, Any]) -> dict[str, Any]:
    """Só os campos de que a Wattwise precisa (minimização, RGPD): nunca email, cidade, contas ligadas, etc."""
    bike = next((x for x in p.get("sportSettings") or [] if "Ride" in (x.get("types") or [])), {})
    out: dict[str, Any] = {}
    if p.get("name"):
        out["nome"] = p["name"].strip()
    if p.get("sex") in ("M", "F"):
        out["sexo"] = p["sex"]
    if p.get("icu_date_of_birth"):
        out["data_nascimento"] = str(p["icu_date_of_birth"])[:10]
    if p.get("icu_weight"):
        out["peso_kg"] = float(p["icu_weight"])
    for campo, chave in (("ftp", "ftp"), ("fc_limiar", "lthr"), ("fc_max", "max_hr")):
        if bike.get(chave):
            out[campo] = {"valor": bike[chave], "fonte": "atleta"}
    if p.get("icu_resting_hr"):
        out["fc_repouso"] = {"valor": p["icu_resting_hr"], "fonte": "atleta"}
    return out


def descomprimir(dados: bytes) -> bytes:
    return gzip.decompress(dados) if dados[:2] == b"\x1f\x8b" else dados


URL_AUTORIZAR = "https://intervals.icu/oauth/authorize"
URL_TOKEN = "https://intervals.icu/api/oauth/token"


def trocar_codigo(client_id: str, client_secret: str, codigo: str, verificador: str, redirect_uri: str) -> dict[str, Any]:
    """Troca o código de autorização pelo token do atleta (tem de ser feito em menos de 2 minutos)."""
    try:
        r = httpx.post(URL_TOKEN, timeout=30, data={"client_id": client_id, "client_secret": client_secret, "code": codigo,
                                                    "code_verifier": verificador, "redirect_uri": redirect_uri})
    except httpx.HTTPError as e:
        raise ErroIntervals(f"sem ligação ao Intervals.icu ({type(e).__name__})") from e
    if r.status_code >= 400:
        raise ErroIntervals(f"Intervals.icu recusou a autorização ({r.status_code})")
    return r.json()


class ClienteIntervals:
    def __init__(self, chave: str | None = None, base: str = BASE, tempo_max_s: float = 60.0, token: str | None = None):
        if token:
            self._http = httpx.Client(base_url=base, timeout=tempo_max_s, headers={"Authorization": f"Bearer {token}"})
            return
        chave = chave if chave is not None else os.environ.get("WATTWISE_INTERVALS_KEY")
        self._http = httpx.Client(base_url=base, timeout=tempo_max_s, auth=("API_KEY", chave) if chave else None)

    def desligar_app(self) -> None:
        """Revoga o token do atleta (quando desliga ou apaga a conta)."""
        try:
            self._http.delete("/disconnect-app")
        except httpx.HTTPError as e:
            raise ErroIntervals(f"sem ligação ao Intervals.icu ({type(e).__name__})") from e

    def _get(self, caminho: str, **params: Any) -> httpx.Response:
        try:
            r = self._http.get(caminho, params=params or None)
        except httpx.HTTPError as e:
            raise ErroIntervals(f"sem ligação ao Intervals.icu ({type(e).__name__})") from e
        if r.status_code in (401, 403):
            raise ErroIntervals(f"Intervals.icu recusou o acesso ({r.status_code}): confirma a chave e a autorização do atleta")
        if r.status_code == 404:
            raise ErroIntervals("Intervals.icu: não encontrado (404)")
        if r.status_code >= 400:
            raise ErroIntervals(f"Intervals.icu respondeu {r.status_code}")
        return r

    def atletas(self) -> list[dict[str, Any]]:
        return self._get("/athletes").json()

    def _enviar(self, metodo: str, caminho: str, corpo: Any, **params: Any) -> httpx.Response:
        try:
            r = self._http.request(metodo, caminho, json=corpo, params=params or None)
        except httpx.HTTPError as e:
            raise ErroIntervals(f"sem ligação ao Intervals.icu ({type(e).__name__})") from e
        if r.status_code >= 400:
            raise ErroIntervals(f"Intervals.icu respondeu {r.status_code} ao escrever no calendário")
        return r

    def enviar_eventos(self, eventos: list[dict[str, Any]]) -> None:
        """Cria ou atualiza (upsert por external_id da mesma app OAuth) treinos no calendário do atleta (D-083)."""
        self._enviar("POST", "/athlete/0/events/bulk", eventos, upsert="true")

    def apagar_eventos(self, ids_externos: list[str]) -> None:
        """Apaga eventos criados por esta app (por external_id); os que não existem são ignorados."""
        if ids_externos:
            self._enviar("PUT", "/athlete/0/events/bulk-delete", [{"external_id": x} for x in ids_externos])

    # ---- calendário pela chave do treinador (D-091): o upsert/apagar por external_id só vale para apps OAuth,
    # por isso aqui lê-se o calendário e trabalha-se pelo número de cada evento.
    def listar_eventos(self, atleta_id: str, oldest: date, newest: date) -> list[dict[str, Any]]:
        return self._get(f"/athlete/{atleta_id}/events", oldest=oldest.isoformat(), newest=newest.isoformat()).json()

    def criar_eventos(self, atleta_id: str, eventos: list[dict[str, Any]]) -> None:
        if eventos:
            self._enviar("POST", f"/athlete/{atleta_id}/events/bulk", eventos)

    def apagar_eventos_por_id(self, atleta_id: str, ids: list[int]) -> None:
        if ids:
            self._enviar("PUT", f"/athlete/{atleta_id}/events/bulk-delete", [{"id": x} for x in ids])

    def atividades(self, atleta_id: str, oldest: date, newest: date) -> list[dict[str, Any]]:
        return self._get(f"/athlete/{atleta_id}/activities", oldest=oldest.isoformat(), newest=newest.isoformat()).json()

    def ficheiro(self, atividade_id: str) -> bytes:
        return self._get(f"/activity/{atividade_id}/file").content

    def perfil(self, atleta_id: str) -> dict[str, Any]:
        return self._get(f"/athlete/{atleta_id}").json()

    def forma(self, atleta_id: str, dia: date) -> dict[str, Any]:
        return self._get(f"/athlete/{atleta_id}/wellness/{dia.isoformat()}").json()

    def bem_estar(self, atleta_id: str, oldest: date, newest: date) -> list[dict[str, Any]]:
        return self._get(f"/athlete/{atleta_id}/wellness", oldest=oldest.isoformat(), newest=newest.isoformat()).json()
