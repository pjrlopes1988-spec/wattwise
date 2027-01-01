"""Dia de prova (D-113): plano de ritmo, aquecimento e alimentação, e o balanço depois.

Tudo por regras e limites no motor.yaml (`dia_prova`); sem LLM. As referências de alimentação são as do
consenso ACSM/AND/DC (Thomas et al., 2016) e de Jeukendrup (2014); os valores de ritmo são provisórios
até o Paulo os validar.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .config import Config, DiaProva

CONTRA = ("contrarrelogio", "cronoescalada")


@dataclass(frozen=True)
class Ritmo:
    tipo: str                           # "alvo" (contrarrelógio/cronoescalada) ou "limites" (prova em grupo)
    alvo: int | None = None             # W para a prova toda
    faixa: tuple[int, int] | None = None
    partida_max: int | None = None      # primeiros minutos: não passar disto
    subidas_max: int | None = None      # em subidas/vento contra (CR) ou nas subidas longas na 1.ª metade (grupo)
    np_min: int | None = None           # grupo: potência normalizada esperada
    np_max: int | None = None
    conselhos: tuple[str, ...] = ()


@dataclass(frozen=True)
class Aquecimento:
    minutos: int
    blocos: tuple[str, ...]
    terminar_antes_min: int


@dataclass(frozen=True)
class Alimentacao:
    carga_dias_antes_g: tuple[int, int] | None   # hidratos por dia nos 1–2 dias antes (provas longas)
    antes_g: int                                 # refeição antes
    antes_horas: int
    durante_g_h: int
    total_g: int
    geis: int
    liquidos_ml_h: tuple[int, int]
    bidoes: int
    conselhos: tuple[str, ...] = ()


@dataclass(frozen=True)
class Guia:
    disciplina: str
    horas: float
    ftp: float | None
    ritmo: Ritmo
    aquecimento: Aquecimento
    alimentacao: Alimentacao
    checklist: tuple[str, ...]


def _interp(tabela: list[list[float]], x: float) -> float:
    if x <= tabela[0][0]:
        return tabela[0][1]
    if x >= tabela[-1][0]:
        return tabela[-1][1]
    for (x0, y0), (x1, y1) in zip(tabela, tabela[1:]):
        if x0 <= x <= x1:
            t = (math.log(x) - math.log(x0)) / (math.log(x1) - math.log(x0))
            return y0 + t * (y1 - y0)
    return tabela[-1][1]


def potencia_sustentavel(ftp: float, minutos: float, f: DiaProva) -> int:
    """Potência média para um esforço contínuo desta duração, em % do FTP (interpolação em log do tempo)."""
    return round(ftp * _interp(f.ftp_pct_por_minutos, minutos))


def _ritmo(disciplina: str, horas: float, ftp: float | None, f: DiaProva) -> Ritmo:
    minutos = horas * 60
    if disciplina in CONTRA:
        conselhos = list(f.conselhos_contra)
        if disciplina == "cronoescalada":
            conselhos.append(f.conselho_cronoescalada)
        if ftp is None:
            return Ritmo("alvo", conselhos=(f.conselho_sem_ftp, *conselhos))
        alvo = potencia_sustentavel(ftp, minutos, f)
        return Ritmo("alvo", alvo, (round(alvo * (1 - f.faixa_pct)), round(alvo * (1 + f.faixa_pct))),
                     partida_max=round(alvo * (1 + f.partida_extra_pct)), subidas_max=round(alvo * (1 + f.subidas_extra_pct)),
                     conselhos=tuple(conselhos))
    conselhos = tuple(f.conselhos_grupo.get(disciplina, f.conselhos_grupo["estrada"]))
    if ftp is None:
        return Ritmo("limites", conselhos=(f.conselho_sem_ftp, *conselhos))
    fi = _interp(f.if_grupo_por_horas, horas)
    return Ritmo("limites", np_min=round(ftp * (fi - f.if_grupo_margem)), np_max=round(ftp * (fi + f.if_grupo_margem)),
                 subidas_max=round(ftp * _interp(f.subidas_grupo_pct_por_horas, horas)), conselhos=conselhos)


def _aquecimento(disciplina: str, horas: float, f: DiaProva) -> Aquecimento:
    curta = horas * 60 <= f.aquecimento_longo_ate_min or disciplina == "btt_xco"
    if curta:
        return Aquecimento(f.aquecimento_curta["minutos"], tuple(f.aquecimento_curta["blocos"]), f.aquecimento_terminar_antes_min)
    return Aquecimento(f.aquecimento_longa["minutos"], tuple(f.aquecimento_longa["blocos"]), f.aquecimento_terminar_antes_min)


def _alimentacao(horas: float, peso_kg: float, f: DiaProva) -> Alimentacao:
    minutos = horas * 60
    g_h = next((g for ate, g in f.hidratos_g_h_por_minutos if minutos <= ate), f.hidratos_g_h_por_minutos[-1][1])
    total = round(g_h * horas)
    ml = tuple(f.liquidos_ml_h)
    bidoes = math.ceil(horas * (ml[0] + ml[1]) / 2 / f.bidao_ml) if minutos > f.comer_a_partir_min else 1
    carga = None
    if minutos >= f.carga_hidratos_a_partir_min:
        carga = (round(peso_kg * f.carga_hidratos_g_kg[0]), round(peso_kg * f.carga_hidratos_g_kg[1]))
    conselhos = list(f.conselhos_alimentacao)
    if g_h > f.hidratos_treinar_intestino_acima_g_h:
        conselhos.insert(0, f.conselho_treinar_intestino)
    return Alimentacao(carga, round(peso_kg * f.refeicao_antes_g_kg), f.refeicao_antes_horas, g_h, total,
                       math.ceil(total / f.gel_g) if total else 0, ml, bidoes, tuple(conselhos))  # type: ignore[arg-type]


def guia_prova(disciplina: str, horas: float, *, ftp: float | None, peso_kg: float, cfg: Config) -> Guia:
    f = cfg.dia_prova
    return Guia(disciplina, horas, ftp, _ritmo(disciplina, horas, ftp, f), _aquecimento(disciplina, horas, f),
                _alimentacao(horas, peso_kg, f), tuple(f.checklist))


# ------------------------------------------------------------------ balanço

@dataclass(frozen=True)
class Balanco:
    pacing: str | None                   # "equilibrado", "forte_demais", "conservador" (só contrarrelógio com potência)
    frases: tuple[str, ...]
    licao: str | None
    dados: dict = field(default_factory=dict)


def balanco(*, disciplina: str, alvo: int | None, potencia_media: float | None, np: float | None,
            metade1: float | None, metade2: float | None, sensacao: int | None, problemas: list[str],
            cfg: Config) -> Balanco:
    f = cfg.dia_prova
    frases: list[str] = []
    pacing = None
    licao = None
    if metade1 and metade2 and disciplina in CONTRA:
        var = (metade2 - metade1) / metade1
        if var < -f.pacing_tolerancia:
            pacing = "forte_demais"
            frases.append(f"Na 2.ª metade fizeste {round(-var * 100)}% menos potência do que na 1.ª "
                          f"({round(metade1)} → {round(metade2)} W): começaste forte demais.")
            licao = f.licoes["partida"]
        elif var > f.pacing_tolerancia:
            pacing = "conservador"
            frases.append(f"Acabaste mais forte do que começaste (+{round(var * 100)}%): havia margem para ir "
                          "mais rápido no início.")
            licao = f.licoes["conservador"]
        else:
            pacing = "equilibrado"
            frases.append(f"Ritmo bem gerido: as duas metades ficaram a {round(abs(var) * 100)}% uma da outra.")
    if alvo and potencia_media:
        d = (potencia_media - alvo) / alvo
        if abs(d) <= f.faixa_pct:
            frases.append(f"Média de {round(potencia_media)} W, dentro do alvo ({alvo} W).")
        elif d < 0:
            frases.append(f"Média de {round(potencia_media)} W, {round(-d * 100)}% abaixo do alvo ({alvo} W).")
        else:
            frases.append(f"Média de {round(potencia_media)} W, {round(d * 100)}% acima do alvo ({alvo} W): "
                          "o teu FTP pode estar acima do registado.")
    elif np and disciplina not in CONTRA:
        frases.append(f"Potência normalizada de {round(np)} W.")
    for p in problemas:
        if p in f.licoes and licao is None:
            licao = f.licoes[p]
    if sensacao is not None:
        frases.append(f.sensacoes[sensacao - 1])
    return Balanco(pacing, tuple(frases), licao)
