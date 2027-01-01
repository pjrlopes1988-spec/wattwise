"""Estagnação: o FTP não sobe apesar de o atleta cumprir o plano → muda-se o estímulo (D-108).

Regra (valores em motor.yaml, secção `estagnacao`):
- compara o eFTP de hoje com o de há `semanas_sem_progresso` semanas;
- só conta se o atleta cumpriu o plano (senão o problema é a regularidade) e fez sessões de qualidade;
- o bloco dá ênfase ao que tem faltado: quem fez sobretudo limiar/sweet spot passa a VO2máx e vice-versa;
- sem esforços máximos recentes, o bloco começa com um teste (o eFTP pode só estar desatualizado);
- depois de um bloco, espera-se `semanas_entre_blocos` até poder haver outro.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta

from ww.config import Config


@dataclass(frozen=True)
class Estimulo:
    inicio: date           # segunda-feira
    fim: date              # domingo
    tipos: tuple[str, ...]
    enfase: str            # chave de estagnacao.blocos
    teste: bool            # a 1.ª semana tem um teste
    criado_em: date


def avaliar_estagnacao(
    eftp_antes: float | None,
    eftp_agora: float | None,
    cumprimento_pct: float | None,
    sessoes_por_tipo: Mapping[str, int],
    hoje: date,
    anterior: Estimulo | None,
    ultimo_esforco_max: date | None,
    cfg: Config,
) -> Estimulo | None:
    e = cfg.estagnacao
    if not eftp_antes or not eftp_agora or cumprimento_pct is None:
        return None
    if (eftp_agora - eftp_antes) / eftp_antes * 100 >= e.min_progresso_pct:
        return None
    if cumprimento_pct < e.cumprimento_minimo_pct or sum(sessoes_por_tipo.values()) < e.min_sessoes_chave:
        return None
    if anterior is not None and hoje <= anterior.fim + timedelta(weeks=e.semanas_entre_blocos):
        return None
    total = sum(sessoes_por_tipo.values())
    intensos = sum(n for t, n in sessoes_por_tipo.items() if t in e.intensos)
    enfase = "limiar" if intensos / total >= e.fracao_intensos_para_limiar else "vo2max"
    inicio = hoje + timedelta(days=7 - hoje.weekday())          # próxima segunda
    teste = ultimo_esforco_max is None or (hoje - ultimo_esforco_max).days > e.dias_sem_esforco_max
    return Estimulo(inicio, inicio + timedelta(days=7 * e.semanas_bloco - 1), tuple(e.blocos[enfase]), enfase, teste, hoje)
