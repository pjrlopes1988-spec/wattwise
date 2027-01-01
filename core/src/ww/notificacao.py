"""Notificação de manhã: o treino do dia e o lembrete do "como correu?" (D-110).

Só o texto e a regra da hora. O envio (Web Push) é do servidor.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from ww.config import Config
from ww.treinos import Treino


@dataclass(frozen=True)
class Mensagem:
    titulo: str
    corpo: str


def mensagem_manha(t: Treino | None, *, papel: str | None, regresso: dict[str, Any] | None,
                   falta_como_correu: bool, cfg: Config, resumo_mes: str | None = None) -> Mensagem | None:
    """None = não se envia (dia parado, ou descanso sem nada a lembrar)."""
    if regresso and regresso.get("fase") == "parado":
        return None
    linhas: list[str] = []
    if regresso:
        linhas.append(f"Regresso, dia {regresso['dia']} de {regresso['total']}: vai com calma.")
    if falta_como_correu:
        linhas.append("Diz como correu o treino de ontem: ajuda a acertar os próximos.")
    if resumo_mes:
        linhas.append(f"O resumo de {resumo_mes} está pronto no Progresso.")
    if t is None:
        if not falta_como_correu and not resumo_mes and not cfg.notificacoes.enviar_no_descanso:
            return None
        return Mensagem("Hoje é dia de descanso", " ".join(linhas) or "Descansar também faz evoluir.")
    minutos = round(t.minutos)
    if papel == "prova":
        return Mensagem(f"Dia de prova: {t.nome}", " ".join(["Boa prova!", *linhas]))
    corpo = f"{t.subtitulo or t.nome} · {minutos} min. Responde à manhã para confirmar o treino."
    return Mensagem(f"Hoje: {t.nome}", " ".join([corpo, *linhas]))


def hora_de_enviar(hora: str, minuto_local: int, dia_local: date, ultimo_envio: date | None, cfg: Config) -> bool:
    """Chegou a hora escolhida (hora local "HH:MM") e ainda não se enviou hoje.
    Passada a janela, já não se envia (ex.: servidor reiniciado ao meio-dia)."""
    h, m = (int(x) for x in hora.split(":"))
    alvo = h * 60 + m
    return ultimo_envio != dia_local and alvo <= minuto_local < alvo + cfg.notificacoes.janela_envio_min
