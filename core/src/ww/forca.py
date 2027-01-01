"""Força e mobilidade para ciclistas (D-114).

A força entra por fase do plano (mais na base, manutenção na construção, ativação na afinação, nada nas
semanas de recuperação) em dias escolhidos por regras: nunca na véspera de intensidade, teste ou prova, nem
nos dias antes de uma prova, nem no dia longo, com 48 h entre sessões. A mobilidade é diária: curta nos dias
com bicicleta, mais longa nos dias de descanso. Parâmetros em `forca` no motor.yaml; exercícios em
config/exercicios.yaml.
"""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from .config import Config

CAMINHO = Path(__file__).resolve().parents[3] / "config" / "exercicios.yaml"


@lru_cache(maxsize=1)
def exercicios() -> dict[str, dict[str, Any]]:
    return yaml.safe_load(CAMINHO.read_text(encoding="utf-8"))


def _bloco_da_semana(fase: str, inicio: date, desde: date | None, cfg: Config) -> str | None:
    f = cfg.forca
    bloco = f.bloco_por_fase.get(fase)
    if bloco is None:
        return None
    if bloco != "leve" and desde is not None and (inicio + timedelta(days=6) - desde).days < f.semanas_adaptacao * 7:
        return "adaptacao"
    return bloco


def planear_forca(plano: Any, atleta: Any, cfg: Config, indisponiveis: frozenset[date] = frozenset()) -> dict[date, str]:
    """Dias de força do plano → bloco (adaptacao, forca, manutencao, leve). Vazio se o atleta não faz força."""
    if not getattr(atleta, "forca_local", None):
        return {}
    f = cfg.forca
    treinos = {t.data: t for t in plano.treinos()}
    provas = [(t.data, t.prioridade or "C") for t in treinos.values() if t.papel == "prova"]
    out: dict[date, str] = {}
    ultimo: date | None = None
    for s in plano.semanas:
        n = f.sessoes_por_fase.get(s.fase, 0)
        bloco = _bloco_da_semana(s.fase, s.inicio, atleta.forca_desde, cfg)
        if not n or bloco is None:
            continue
        candidatos: list[tuple[int, date]] = []
        for k in range(7):
            d = s.inicio + timedelta(days=k)
            t, amanha = treinos.get(d), treinos.get(d + timedelta(days=1))
            if atleta.disponibilidade[d.weekday()] == 0 or d in indisponiveis or d.weekday() == atleta.dia_longo:
                continue
            if t is not None and t.papel in ("prova", "teste", "dia_longo"):
                continue
            if amanha is not None and (amanha.alta_intensidade or amanha.papel in ("prova", "teste")):
                continue
            if any(0 < (dp - d).days <= f.dias_sem_forca_antes_prova.get(pr, 2) for dp, pr in provas):
                continue
            if t is None:
                nota = 2
            elif t.alta_intensidade:
                nota = 0 if t.minutos <= f.bicicleta_max_min_mesmo_dia_intenso else 3
            else:
                nota = 1
            candidatos.append((nota, d))
        escolhidos: list[date] = []
        for _, d in sorted(candidatos):
            if len(escolhidos) == n:
                break
            if all(abs((d - x).days) >= f.dias_entre_sessoes for x in escolhidos + ([ultimo] if ultimo else [])):
                escolhidos.append(d)
        for d in sorted(escolhidos):
            out[d] = bloco
        if escolhidos:
            ultimo = max(escolhidos)
    return out


def sessao(bloco: str, local: str, cfg: Config, series_menos: int = 0) -> dict[str, Any]:
    """A sessão de força pronta a mostrar: exercícios na versão de casa ou de ginásio, com séries × reps."""
    f = cfg.forca
    b = f.blocos[bloco]
    ex = exercicios()
    series = max(1, b.series - series_menos)
    lista = []
    for e in b.exercicios:
        core = e in ex["core"]
        info = ex["core"][e] if core else ex["forca"][e]
        quant = f.segundos_core if core and e in ("prancha", "prancha_lateral") else b.reps[local]
        cada = (info.get("cada") or {}).get(local)
        lista.append({"id": e, "nome": info[local], "dica": info["dica"],
                      "prescricao": f"{series} × {quant}" + (f" ({cada})" if cada else "")})
    return {"bloco": bloco, "nome": b.nome, "minutos": b.minutos, "series": series, "esforco": b.esforco,
            "descanso_s": b.descanso_s, "local": local, "exercicios": lista}


def mobilidade(com_bicicleta: bool, cfg: Config) -> dict[str, Any]:
    r = cfg.forca.mobilidade_curta if com_bicicleta else cfg.forca.mobilidade_longa
    ex = exercicios()["mobilidade"]
    return {"tipo": "curta" if com_bicicleta else "longa", "minutos": r.minutos,
            "exercicios": [{"id": e, "nome": ex[e]["nome"], "dica": ex[e]["dica"], "segundos": r.segundos} for e in r.exercicios]}
