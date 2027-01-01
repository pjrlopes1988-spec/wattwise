"""Porque é que o plano mudou? (D-115)

Guarda-se uma fotografia dos próximos dias do plano. Sempre que o plano é refeito (ou se nota que mudou),
compara-se com a fotografia e regista-se o que mudou, dia a dia, com o motivo. Sem LLM: os motivos são
textos fixos no motor.yaml (`historico_plano.motivos`).
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any


def agenda(plano: Any, desde: date, dias: int) -> dict[str, dict[str, Any]]:
    """Os treinos de `desde` a `desde + dias`, no essencial: nome, tipo, minutos, papel."""
    fim = desde + timedelta(days=dias)
    return {t.data.isoformat(): {"nome": t.treino.nome, "tipo": t.treino.tipo, "minutos": t.minutos, "papel": t.papel}
            for t in plano.treinos() if desde <= t.data < fim}


def diferencas(antes: dict[str, dict[str, Any]], depois: dict[str, dict[str, Any]], desde: date, fim: date,
               tolerancia_min: int) -> list[dict[str, Any]]:
    """Dia a dia, o que mudou entre as duas fotografias (só de `desde` em diante e dentro das duas janelas)."""
    out = []
    for d in sorted(set(antes) | set(depois)):
        if not desde.isoformat() <= d < fim.isoformat():
            continue
        a, b = antes.get(d), depois.get(d)
        if a is None and b is None:
            continue
        if a is not None and b is not None and a["nome"] == b["nome"] and a["tipo"] == b["tipo"] \
                and abs(a["minutos"] - b["minutos"]) <= tolerancia_min:
            continue
        out.append({"data": d, "antes": a, "depois": b})
    return out


def registar(historico: list[dict[str, Any]], antes: dict[str, dict[str, Any]] | None, depois: dict[str, dict[str, Any]],
             hoje: date, motivo: str, texto: str, janela_dias: int, tolerancia_min: int, maximo: int) -> list[dict[str, Any]]:
    """Junta um registo ao histórico se a fotografia mudou. Sem fotografia anterior (plano novo) não regista nada.
    Mudanças seguidas com o mesmo motivo no mesmo dia juntam-se num registo só."""
    if antes is None:
        return historico
    # só os dias que estavam nas duas janelas: um dia novo que entra na janela com o passar do tempo não é mudança
    ultimo_antes = max(antes) if antes else hoje.isoformat()
    fim = min(hoje + timedelta(days=janela_dias), date.fromisoformat(ultimo_antes) + timedelta(days=1))
    dif = diferencas(antes, depois, hoje, fim, tolerancia_min)
    if not dif:
        return historico
    novo = {"em": hoje.isoformat(), "motivo": motivo, "texto": texto, "mudancas": dif}
    if historico and historico[-1]["em"] == novo["em"] and historico[-1]["motivo"] == motivo:
        junto = {m["data"]: m for m in historico[-1]["mudancas"]}
        for m in dif:
            junto[m["data"]] = {"data": m["data"], "antes": junto.get(m["data"], m)["antes"], "depois": m["depois"]}
        mud = [m for m in sorted(junto.values(), key=lambda x: x["data"]) if m["antes"] != m["depois"]]
        return historico[:-1] + ([{**novo, "mudancas": mud}] if mud else [])
    return (historico + [novo])[-maximo:]
