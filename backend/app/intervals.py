"""Cliente do Intervals.icu (D-074): só as três chamadas que a Wattwise usa, todas de leitura.

- GET /api/v1/athletes                          atletas que o treinador treina ou segue
- GET /api/v1/athlete/{id}/activities           lista de atividades entre duas datas
- GET /api/v1/activity/{id}/file                ficheiro original (FIT; pode vir comprimido em gzip)

Autenticação: chave do treinador por "Basic" com utilizador "API_KEY". A chave vem da variável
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


def descomprimir(dados: bytes) -> bytes:
    return gzip.decompress(dados) if dados[:2] == b"\x1f\x8b" else dados


class ClienteIntervals:
    def __init__(self, chave: str | None = None, base: str = BASE, tempo_max_s: float = 60.0):
        chave = chave if chave is not None else os.environ.get("WATTWISE_INTERVALS_KEY")
        self._http = httpx.Client(base_url=base, timeout=tempo_max_s, auth=("API_KEY", chave) if chave else None)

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

    def atividades(self, atleta_id: str, oldest: date, newest: date) -> list[dict[str, Any]]:
        return self._get(f"/athlete/{atleta_id}/activities", oldest=oldest.isoformat(), newest=newest.isoformat()).json()

    def ficheiro(self, atividade_id: str) -> bytes:
        return self._get(f"/activity/{atividade_id}/file").content
