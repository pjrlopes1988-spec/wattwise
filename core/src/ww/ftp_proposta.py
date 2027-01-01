"""Propostas de alteração do FTP ao atleta (spec 6.1 e 7.6).

Regras:
- Nenhuma alteração é aplicada em silêncio: tudo é proposto, com explicação.
- Alterações abaixo de `alteracao_minima_pct` não geram proposta.
- Subidas acima de `subida_sem_confirmacao_max_pct` exigem um 2.º esforço (outra atividade)
  ou treinos de limiar cumpridos. Sem isso, propõe-se só a subida até esse limite (D-024).
- Descidas só com ≥ `descida_minimo_dias_dados` dias de dados de potência e no máximo
  `descida_max_pct` por proposta (D-034).
- Sem resposta em `dias_para_resposta` dias: descidas aplicam-se; subidas expiram.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from typing import Literal

from ww.config import Config
from ww.eftp import Estimativa

Tipo = Literal["subida", "descida", "teste"]
Estado = Literal["pendente", "aplicada_automaticamente", "expirada"]
Motivo = Literal["novo_esforco", "subida_confirmada", "subida_limitada_aguarda_confirmacao", "sem_esforcos_recentes",
                 "ftp_desatualizado", "diferenca_grande"]


@dataclass(frozen=True)
class Proposta:
    criada_em: date
    ftp_atual: float
    ftp_proposto: float
    estimativa: float          # eFTP calculado, antes de qualquer limite
    tipo: Tipo
    motivo: Motivo
    atividades: tuple[str, ...]  # atividades que justificam a proposta

    @property
    def variacao_pct(self) -> float:
        return (self.ftp_proposto - self.ftp_atual) / self.ftp_atual * 100.0


def avaliar(
    ftp_atual: float,
    estimativa: Estimativa | None,
    *,
    por_atividade: Mapping[str, float],
    confirmado_por_treinos_limiar: bool,
    hoje: date,
    cfg: Config,
    dias_com_dados_potencia: int,
    modo: str = "automatico",
    esforco_recente: bool = False,
) -> Proposta | None:
    # Modo manual: o atleta gere o FTP; a app nunca propõe mudanças (mostra o eFTP só como informação) (D-071)
    if modo == "manual" or estimativa is None or ftp_atual <= 0:
        return None
    c = cfg.eftp
    est = estimativa.ftp
    variacao = (est - ftp_atual) / ftp_atual * 100.0
    if abs(variacao) < c.alteracao_minima_pct:
        return None

    atividades = tuple(sorted({e.atividade_id for e in estimativa.esforcos}))

    if variacao < 0:
        # Sem histórico suficiente, um eFTP baixo pode ser só uma sessão que não foi máxima (D-034)
        if dias_com_dados_potencia < c.descida_minimo_dias_dados:
            return None
        recentes = esforco_recente or any((hoje - e.data).days <= cfg.eftp.decaimento_carencia_dias
                                          for e in estimativa.esforcos)
        # D-120: sem esforços recentes, ou com o eFTP muito abaixo, o mais provável é faltarem esforços máximos
        # (o CP só com treino subestima o de prova): pede-se um teste em vez de descer o FTP
        if not recentes:
            return Proposta(hoje, ftp_atual, ftp_atual, est, "teste", "ftp_desatualizado", atividades)
        if -variacao > c.teste_se_descida_maior_pct:
            return Proposta(hoje, ftp_atual, ftp_atual, est, "teste", "diferenca_grande", atividades)
        proposto = max(est, ftp_atual * (1.0 - c.descida_max_pct / 100.0))
        return Proposta(hoje, ftp_atual, proposto, est, "descida", "novo_esforco", atividades)

    limite = ftp_atual * (1.0 + c.subida_sem_confirmacao_max_pct / 100.0)
    if est <= limite:
        return Proposta(hoje, ftp_atual, est, est, "subida", "novo_esforco", atividades)

    apoio = sorted(a for a, v in por_atividade.items() if v >= limite)
    if len(apoio) >= 2 or confirmado_por_treinos_limiar:
        return Proposta(hoje, ftp_atual, est, est, "subida", "subida_confirmada", tuple(apoio) or atividades)

    return Proposta(hoje, ftp_atual, limite, est, "subida", "subida_limitada_aguarda_confirmacao", atividades)


def estado_sem_resposta(proposta: Proposta, hoje: date, cfg: Config) -> Estado:
    """O que acontece a uma proposta que o atleta ainda não aceitou nem recusou."""
    if proposta.tipo == "teste":      # pedido de teste: fica à vista uns dias; nunca muda o FTP sozinho
        return "pendente" if (hoje - proposta.criada_em).days < cfg.eftp.dias_pedido_teste else "expirada"
    if (hoje - proposta.criada_em).days < cfg.eftp.dias_para_resposta:
        return "pendente"
    return "aplicada_automaticamente" if proposta.tipo == "descida" else "expirada"


def ha_esforco_recente(esforcos: Iterable[tuple[date, int, float]], hoje: date, cfg: Config) -> bool:
    """Houve nas últimas semanas um esforço perto do melhor do atleta (D-121a)?

    O melhor de cada duração pode ser de há 2 meses; se nas últimas 4 semanas o atleta chegou a `esforco_recente_pct`
    desse melhor num esforço de pelo menos `esforco_recente_min_s`, continua a ir a fundo: o FTP não está "desatualizado".
    esforcos: (data, duração em s, potência) de cada volta dos últimos 90 dias.
    """
    c = cfg.eftp
    melhor: dict[int, float] = {}
    lista = [(d, s, p) for d, s, p in esforcos if s >= c.esforco_recente_min_s and (hoje - d).days <= 90]
    for _, s, p in lista:
        melhor[s] = max(p, melhor.get(s, 0.0))
    return any((hoje - d).days <= c.decaimento_carencia_dias and p >= melhor[s] * c.esforco_recente_pct / 100
               for d, s, p in lista)
