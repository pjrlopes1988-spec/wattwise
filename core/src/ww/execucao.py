"""Execução do treino intervalo a intervalo (D-101).

Cada intervalo de trabalho do treino proposto (passo com alvo >= `trabalho_pct_min` do FTP e pelo menos
`duracao_minima_s`) é procurado na volta pela duração: para cada duração, as N janelas sem sobreposição
com a potência média mais alta, atribuídas aos passos pela ordem do tempo. Assim funciona outdoor, com
aquecimentos de duração diferente e sem depender do botão de volta. Determinístico; limites em motor.yaml.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Sequence

import numpy as np

from ww.config import Config
from ww.treinos import Passo

Estado = Literal["no_alvo", "abaixo", "acima", "nao_feito"]


@dataclass(frozen=True)
class IntervaloFeito:
    n: int                          # 1, 2, 3… pela ordem do treino
    segundos: int
    alvo_w: tuple[int, int]
    media_w: int | None             # None se não foi feito
    inicio_s: int | None            # segundos desde o início da volta
    estado: Estado
    quebra_min: int | None = None   # minuto do intervalo em que a potência caiu abaixo do alvo


def _medias(p: np.ndarray, n: int) -> np.ndarray:
    c = np.concatenate([[0.0], np.cumsum(p)])
    return (c[n:] - c[:-n]) / n


def comparar_intervalos(passos: Sequence[Passo], potencia: np.ndarray, ftp: float, cfg: Config) -> list[IntervaloFeito]:
    e = cfg.execucao
    trabalho = [(i, p) for i, p in enumerate(passos)
                if p.rampa is None and p.pct_min >= e.trabalho_pct_min and p.segundos >= e.duracao_minima_s]
    if not trabalho or ftp <= 0 or not np.any(np.isfinite(potencia)):
        return []
    pot = np.nan_to_num(np.asarray(potencia, dtype=float), nan=0.0)
    usado = np.zeros(len(pot), dtype=bool)
    janela: dict[int, int] = {}                                    # índice do passo → início na volta
    for dur in sorted({p.segundos for _, p in trabalho}, reverse=True):
        grupo = [i for i, p in trabalho if p.segundos == dur]
        if len(pot) < dur:
            continue
        m = _medias(pot, dur)
        ocup = _medias(usado.astype(float), dur) > 0
        m = np.where(ocup, -np.inf, m)
        escolhidos: list[int] = []
        for _ in grupo:
            k = int(np.argmax(m))
            if not np.isfinite(m[k]):
                break
            escolhidos.append(k)
            m[max(0, k - dur + 1):k + dur] = -np.inf
        for i, k in zip(grupo, sorted(escolhidos)):
            janela[i] = k
            usado[k:k + dur] = True
    out = []
    for n, (i, p) in enumerate(trabalho, start=1):
        lo, hi = p.pct_min / 100 * ftp, p.pct_max / 100 * ftp
        alvo = (round(lo), round(hi))
        k = janela.get(i)
        media = float(pot[k:k + p.segundos].mean()) if k is not None else 0.0
        if k is None or media < e.nao_feito_abaixo_de * lo:
            out.append(IntervaloFeito(n, p.segundos, alvo, None, None, "nao_feito"))
            continue
        minimo = lo * (1 - e.tolerancia)
        estado: Estado = "abaixo" if media < minimo else "acima" if media > hi * (1 + e.tolerancia) else "no_alvo"
        quebra = None
        if estado == "abaixo":
            seg = pot[k:k + p.segundos]
            r = _medias(seg, min(60, p.segundos))
            inicio = min(30, len(r) - 1)
            abaixo = np.nonzero(r[inicio:] < minimo)[0]
            if abaixo.size:
                quebra = round((inicio + int(abaixo[0]) + min(60, p.segundos)) / 60)
        out.append(IntervaloFeito(n, p.segundos, alvo, round(media), k, estado, quebra))
    return out
