"""Horas de treino por semana → minutos disponíveis em cada dia (D-092).

O atleta diz quantas horas tem por semana, em que dias pode treinar e qual é o dia longo.
Cada dia recebe uma parte proporcional ao seu peso (dia longo > outro dia de fim de semana > dia útil),
arredondada a `plano.arredondar_min`, com pelo menos `plano.duracao_minima_treino_min` por dia.
O que sobra ou falta do arredondamento vai para o dia longo, para a soma bater certo com as horas pedidas.
"""
from __future__ import annotations

from collections.abc import Sequence

from ww.config import Config

SABADO, DOMINGO = 5, 6
MAX_DIA_MIN = 720


class HorasInvalidas(ValueError):
    pass


def repartir_horas(horas_semana: float, dias: Sequence[int], dia_longo: int | None,
                   cfg: Config) -> tuple[int, int, int, int, int, int, int]:
    p, passo, minimo = cfg.perfil, cfg.plano.arredondar_min, cfg.plano.duracao_minima_treino_min
    dias = sorted(set(dias))
    if not p.horas_semana_min <= horas_semana <= p.horas_semana_max:
        raise HorasInvalidas(f"as horas por semana têm de estar entre {p.horas_semana_min:g} e {p.horas_semana_max:g}")
    if not dias or any(not 0 <= d <= 6 for d in dias):
        raise HorasInvalidas("escolhe pelo menos um dia para treinar")
    if dia_longo not in dias:
        raise HorasInvalidas("o dia longo tem de ser um dos dias em que treinas")
    total = round(horas_semana * 60 / passo) * passo
    if total < minimo * len(dias):
        raise HorasInvalidas(f"{horas_semana:g} h não chegam para {len(dias)} dias (pelo menos {minimo} min por dia)")

    def peso(d: int) -> float:
        if d == dia_longo:
            return p.peso_dia_longo
        return p.peso_fim_de_semana if d in (SABADO, DOMINGO) else p.peso_dia_util

    soma = sum(peso(d) for d in dias)
    mins = {d: max(minimo, round(total * peso(d) / soma / passo) * passo) for d in dias}
    # acerto: a diferença vai para o dia longo; se ele não puder baixar mais, tira-se aos maiores dos outros
    mins[dia_longo] += total - sum(mins.values())
    while mins[dia_longo] < minimo:
        outro = max((d for d in dias if d != dia_longo and mins[d] - passo >= minimo), key=lambda d: mins[d])
        mins[outro] -= passo
        mins[dia_longo] += passo
    if any(m > MAX_DIA_MIN for m in mins.values()):
        raise HorasInvalidas("demasiadas horas para tão poucos dias: escolhe mais dias")
    return tuple(mins.get(d, 0) for d in range(7))  # type: ignore[return-value]
