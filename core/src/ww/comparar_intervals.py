"""Comparar com o Intervals.icu (D-118): os números da Wattwise lado a lado com os do Intervals, volta a volta.

Só compara; não muda nada. Diz onde a diferença passa a tolerância e, quando dá, porquê (FTP diferente,
fonte da carga diferente, potência normalizada diferente). Sem LLM.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


def _pct(a: float | None, b: float | None) -> float | None:
    if a is None or b is None or not b:
        return None
    return (a - b) / b * 100


@dataclass(frozen=True)
class Linha:
    data: str
    minutos: int
    ww: dict[str, Any]
    iv: dict[str, Any]
    dif: dict[str, float | None]
    fora: bool
    motivos: tuple[str, ...] = ()


@dataclass(frozen=True)
class Comparacao:
    n: int
    dentro: int
    media_abs: dict[str, float | None]
    linhas: tuple[Linha, ...]
    forma: dict[str, Any] | None = None
    conclusao: str = ""
    extra: dict[str, Any] = field(default_factory=dict)


def comparar_volta(data: str, minutos: int, ww: dict[str, Any], iv: dict[str, Any], tol: float) -> Linha:
    """ww/iv: carga, np, if_, ftp; ww também fonte (potencia/fc/…); iv também power_load e hr_load."""
    dif = {"carga": _pct(ww.get("carga"), iv.get("carga")), "np": _pct(ww.get("np"), iv.get("np")),
           "if_": _pct(ww.get("if_"), iv.get("if_"))}
    fora = any(v is not None and abs(v) > tol for v in dif.values())
    motivos: list[str] = []
    if fora:
        fw, fi = ww.get("ftp"), iv.get("ftp")
        if fw and fi and abs(fw - fi) / fi * 100 > 1:
            txt = f"FTP diferente nesse dia (Wattwise {round(fw)} W, Intervals {round(fi)} W)"
            if ww.get("carga") is not None and iv.get("carga") and ww.get("fonte") == "potencia":
                ajustada = ww["carga"] * (fw / fi) ** 2
                if abs(_pct(ajustada, iv["carga"]) or 0) <= tol:
                    txt += ": com o mesmo FTP a carga bate certo"
            motivos.append(txt)
        if ww.get("fonte") == "potencia" and not iv.get("power_load") and iv.get("hr_load"):
            motivos.append("a Wattwise usou a potência e o Intervals a frequência cardíaca")
        elif ww.get("fonte") in ("fc", "fc_personalizado") and iv.get("power_load"):
            motivos.append("a Wattwise usou a frequência cardíaca e o Intervals a potência")
        elif ww.get("fonte") == "rpe":
            motivos.append("a Wattwise só teve o \"como correu?\" para estimar a carga")
        if dif["np"] is not None and abs(dif["np"]) > tol:
            motivos.append("potência normalizada diferente (tratamento das pausas ou dados em falta)")
        elif not motivos and dif["carga"] is not None and abs(dif["carga"]) > tol \
                and all(dif[k] is not None and abs(dif[k]) <= tol for k in ("np", "if_")):
            tw, ti = ww.get("tempo_min"), iv.get("tempo_min")
            extra = f" (Wattwise {round(tw)} min, Intervals {round(ti)} min)" if tw and ti and round(tw) != round(ti) else ""
            motivos.append("NP e IF batem certo: a diferença vem do tempo contado em movimento" + extra
                           + " — paragens e quebras na gravação contadas de forma diferente; pesa pouco na Condição")
        if not motivos:
            motivos.append("sem causa evidente: vale a pena ver esta volta")
    return Linha(data, minutos, ww, iv, dif, fora, tuple(motivos))


def resumir(linhas: list[Linha], forma: dict[str, Any] | None, tol: float) -> Comparacao:
    def media(k: str) -> float | None:
        xs = [abs(x.dif[k]) for x in linhas if x.dif.get(k) is not None]
        return round(sum(xs) / len(xs), 1) if xs else None
    dentro = sum(1 for x in linhas if not x.fora)
    medias = {k: media(k) for k in ("carga", "np", "if_")}
    if not linhas:
        concl = "Ainda não há voltas importadas do Intervals para comparar."
    elif dentro == len(linhas):
        concl = f"Todas as {len(linhas)} voltas batem certo com o Intervals (diferença até {tol:g}%)."
    else:
        concl = (f"{dentro} de {len(linhas)} voltas batem certo (até {tol:g}%). "
                 f"{len(linhas) - dentro} têm diferenças maiores; a causa provável está em cada uma.")
    if forma and forma.get("dif_condicao") is not None and abs(forma["dif_condicao"]) > tol:
        concl += " A Condição também difere: normalmente é a soma das diferenças de carga e das voltas que só estão numa das apps."
    if forma and forma.get("dif_fadiga") is not None and abs(forma["dif_fadiga"]) > tol:
        o7 = (forma.get("outros_7d") or {})
        if o7.get("carga"):
            concl += (f" A Fadiga do Intervals inclui {o7['n']} atividade(s) fora da bicicleta nos últimos 7 dias"
                      f" (carga {round(o7['carga'])}) que a Wattwise não conta (só conta corrida e ginásio): é daí que vem a diferença.")
        elif forma.get("dias_diferentes"):
            dd = forma["dias_diferentes"]
            txt = "; ".join(f"{x['data'][8:10]}/{x['data'][5:7]}: {round(x['wattwise'])} vs {round(x['intervals'])}" for x in dd[:4])
            concl += f" A Fadiga difere porque a carga de alguns dias não é igual nas duas apps ({txt})."
        else:
            concl += (" A Fadiga difere, mas a carga dos últimos 14 dias é igual nas duas apps: a diferença vem"
                      " de como o Intervals calcula a Fadiga, não das tuas voltas.")
    return Comparacao(len(linhas), dentro, medias, tuple(sorted(linhas, key=lambda x: x.data, reverse=True)), forma, concl)
