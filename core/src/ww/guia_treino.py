"""Guia do treino para o atleta: para que serve, no que ajuda, como se faz, como se deve sentir (D-082).

Texto determinístico (sem LLM), feito a partir do tipo e da estrutura dos passos. Os alvos usam
os mesmos watts/FC/esforço percebido do ecrã (ww.alvos); sem FTP, em % do FTP.
"""

from __future__ import annotations

from typing import Any

from ww.alvos import RPE_POR_ZONA, _dur, descrever
from ww.config import Config
from ww.metrics.power import zona
from ww.treinos import Passo, Treino

LIMIAR_FACIL = 76          # % FTP: abaixo disto é aquecimento / recuperação entre esforços

OBJETIVO = {
    "recuperacao": "Pedalada muito leve para recuperar.",
    "resistencia": "Resistência aeróbia (Z2): constrói a base aeróbia.",
    "tempo": "Blocos a ritmo de tempo (Z3): sustentado, mas controlado.",
    "sweetspot": "Sweet spot (88–94% do FTP): muito trabalho útil para o FTP com fadiga moderada.",
    "limiar": "Blocos ao limiar (FTP): o esforço que aguentas cerca de uma hora.",
    "vo2max": "Intervalos de VO2máx: esforços de alguns minutos perto do teu máximo aeróbio.",
    "anaerobio": "Esforços curtos e muito intensos, acima do VO2máx.",
    "forca": "Força na bicicleta: blocos com cadência baixa e muita força por pedalada.",
    "teste": "Teste para medir o teu FTP.",
    "prova": "Dia de prova.",
}

AJUDA = {
    "recuperacao": ["Ajuda a recuperar: ativa a circulação nas pernas sem acrescentar fadiga.",
                    "Assim chegas mais fresco aos próximos treinos duros."],
    "resistencia": ["Desenvolve a base aeróbia: mais mitocôndrias e capilares nos músculos.",
                    "Ensina o corpo a usar mais gordura como combustível e a poupar glicogénio, para aguentares mais horas.",
                    "É a base que permite tirar proveito dos treinos de intensidade."],
    "tempo": ["Melhora a resistência a um ritmo sustentado: rodar em grupo, subidas longas, puxar na frente.",
              "Torna mais económico o ritmo de prova de fundo e prepara-te para blocos mais duros."],
    "sweetspot": ["Sobe o FTP com uma fadiga menor do que os treinos ao limiar.",
                  "Treina-te para aguentar esforços longos perto do limiar: subidas de 20–60 min e ritmo alto em grupo."],
    "limiar": ["Sobe diretamente o FTP: aguentas mais potência antes de acumular lactato.",
               "É o ritmo de contrarrelógio e de subidas de 20–60 min."],
    "vo2max": ["Aumenta o teu teto aeróbio (VO2máx), e um teto mais alto puxa o FTP para cima.",
               "Ajuda nas subidas curtas de 3–8 min, nas fugas e a fechar buracos."],
    "anaerobio": ["Desenvolve a capacidade anaeróbia e a tolerância ao lactato.",
                  "Ajuda nos ataques, nas mudanças de ritmo, nas rampas curtas e muito inclinadas e nos finais de prova."],
    "forca": ["Desenvolve força específica na bicicleta: mais força em cada pedalada.",
              "Ajuda nas subidas inclinadas e nos arranques, e torna a pedalada mais económica quando cansas."],
    "teste": ["Mede o teu FTP, para que os alvos de todos os treinos fiquem certos para ti.",
              "Com o FTP certo, os treinos não ficam nem fáceis demais nem impossíveis."],
    "prova": ["É o objetivo para que treinaste. Gere o esforço e aproveita."],
}

SENSACAO = {
    "recuperacao": "Muito fácil (2/10): consegues conversar à vontade. Se custar, abranda.",
    "resistencia": "Fácil a moderado (3–4/10): consegues falar em frases completas.",
    "teste": "Máximo sustentável: o objetivo é a melhor média possível, a começar controlado e a acabar forte.",
}


def guiar(t: Treino, *, ftp: float | None, fc_limiar: float | None, potencia: bool, cfg: Config) -> dict[str, Any]:
    kw = {"ftp": ftp, "fc_limiar": fc_limiar, "potencia": potencia, "cfg": cfg}
    passos = list(t.passos)
    return {"objetivo": OBJETIVO.get(t.tipo, ""), "ajuda": AJUDA.get(t.tipo, []) + _extras(t, passos),
            "como": _como(passos, kw), "sensacao": _sensacao(t, passos, cfg), "dicas": _dicas(t, passos)}


# ------------------------------------------------------------ como se faz
def _alvo(p: Passo, kw: dict[str, Any]) -> str:
    if kw["potencia"] and not kw["ftp"]:
        a, b = round(p.pct_min), round(p.pct_max)
        if p.rampa:
            ini, fim = (a, b) if p.rampa == "sobe" else (b, a)
            return f"a subir de {ini} para {fim}% do FTP" if ini < fim else f"a descer de {ini} para {fim}% do FTP"
        return f"{a}% do FTP" if a == b else f"{a}–{b}% do FTP"
    txt = descrever(p, **kw)
    if txt.startswith("rampa "):
        return txt.replace("rampa ", "a progredir ")
    return txt


def _frase(p: Passo, kw: dict[str, Any]) -> str:
    alvo = _alvo(p, kw)
    return f"{_dur(p.segundos)} {alvo}" if alvo.startswith("a ") else f"{_dur(p.segundos)} a {alvo}"


def _como(passos: list[Passo], kw: dict[str, Any]) -> list[str]:
    if not passos:
        return []
    ini, fim = 0, len(passos)
    linhas_ini: list[str] = []
    linhas_fim: list[str] = []
    if len(passos) > 2 and passos[0].pct_medio < LIMIAR_FACIL:
        linhas_ini.append(f"Aquecimento: {_frase(passos[0], kw)}.")
        ini = 1
    if fim - ini > 1 and passos[-1].pct_medio < LIMIAR_FACIL:
        linhas_fim.append(f"Arrefecimento: {_frase(passos[-1], kw)}.")
        fim -= 1
    meio = passos[ini:fim]
    grupos: list[tuple[list[Passo], int]] = []
    i = 0
    while i < len(meio):
        melhor = (1, 1)                                    # (tamanho do bloco, repetições)
        for tam in (1, 2, 3, 4):
            bloco = meio[i:i + tam]
            if len(bloco) < tam:
                break
            rep = 1
            while meio[i + rep * tam:i + (rep + 1) * tam] == bloco:
                rep += 1
            if rep > 1 and rep * tam > melhor[0] * melhor[1]:
                melhor = (tam, rep)
        tam, rep = melhor
        grupos.append((meio[i:i + tam], rep))
        i += tam * rep
    linhas = _series(grupos, kw)
    if not linhas_ini and not linhas_fim and len(linhas) == 1:
        return [f"Contínuo: {linhas[0][0].lower()}{linhas[0][1:]}"]
    return linhas_ini + linhas + linhas_fim


def _series(grupos: list[tuple[list[Passo], int]], kw: dict[str, Any]) -> list[str]:
    """Séries: [grupo repetido + pausa fácil] que se repete → '3 séries de: … Entre séries: 5 min …'."""
    out, i = [], 0
    while i < len(grupos):
        g = grupos[i]
        n = 1
        if g[1] > 1 and i + 1 < len(grupos) and grupos[i + 1][1] == 1 and len(grupos[i + 1][0]) == 1 \
                and grupos[i + 1][0][0].pct_medio < LIMIAR_FACIL:
            pausa = grupos[i + 1]
            while grupos[i + 2 * n:i + 2 * n + 1] == [g] and (grupos[i + 2 * n + 1:i + 2 * n + 2] in ([pausa], [])):
                n += 1
        if n > 1:
            ultimo_sem_pausa = i + 2 * n - 1 >= len(grupos) or grupos[i + 2 * n - 1] != grupos[i + 1]
            out.append(f"{n} séries de: {_bloco(*g, kw)[:-1]}. Entre séries: {_frase(grupos[i + 1][0][0], kw)} fácil.")
            i += 2 * n - (1 if ultimo_sem_pausa else 0)
        else:
            out.append(_bloco(*g, kw))
            i += 1
    return out


def _bloco(bloco: list[Passo], rep: int, kw: dict[str, Any]) -> str:
    esforcos = [p for p in bloco if p.pct_medio >= LIMIAR_FACIL]
    if rep > 1 and len(bloco) == 2 and len(esforcos) == 1 and bloco[0] is esforcos[0]:
        return f"{rep} × {_frase(bloco[0], kw)}, com {_frase(bloco[1], kw)} fácil entre cada."
    txt = ", depois ".join(_frase(p, kw) for p in bloco)
    return f"{rep} × ({txt})." if rep > 1 else f"{txt[0].upper()}{txt[1:]}."


# ------------------------------------------------------------ extras, sensação e dicas
def _extras(t: Treino, passos: list[Passo]) -> list[str]:
    out = []
    if t.tipo != "forca" and any(p.cadencia and p.cadencia[1] <= 70 for p in passos):
        out.append("Os blocos em cadência baixa treinam a força por pedalada, útil nas subidas.")
    if any(p.pct_medio >= 150 and p.segundos <= 30 for p in passos):
        out.append("Os sprints treinam a potência máxima e a explosão para arrancar e disputar chegadas.")
    if any(p.cadencia and p.cadencia[0] >= 100 for p in passos):
        out.append("A cadência alta melhora a coordenação e a fluidez da pedalada.")
    trab = [p.pct_medio for p in passos if p.pct_medio >= LIMIAR_FACIL]
    if any(a > 100 and 85 <= b < 100 for a, b in zip(trab, trab[1:])):
        out.append("Alternar acima e abaixo do limiar ensina o corpo a limpar o lactato sem parar, como numa prova com mudanças de ritmo.")
    if t.minutos >= 150:
        out.append("A duração longa treina o corpo (e a cabeça) para as horas de uma prova de fundo, incluindo comer e beber em andamento.")
    return out


def _sensacao(t: Treino, passos: list[Passo], cfg: Config) -> str:
    if t.tipo in SENSACAO:
        return SENSACAO[t.tipo]
    trab = [p for p in passos if p.pct_medio >= LIMIAR_FACIL]
    if not trab:
        return SENSACAO["resistencia"]
    principal = max(trab, key=lambda p: p.segundos * p.pct_medio)
    z = zona(principal.pct_medio, 100, cfg.potencia.zonas_coggan_limites_pct)
    fala = {3: "só frases curtas", 4: "só palavras soltas", 5: "quase não consegues falar"}.get(z, "não consegues falar")
    return f"Nos esforços: {RPE_POR_ZONA[z]}, {fala}. Entre esforços, pedala solto para recuperar."


def _dicas(t: Treino, passos: list[Passo]) -> list[str]:
    out = []
    intenso = any(p.pct_medio >= 88 for p in passos)
    if t.ambiente == "indoor":
        out.append("No rolo: usa uma ventoinha e tem água à mão, porque sem vento aqueces depressa.")
        if intenso:
            out.append("Em modo ERG, mantém a cadência constante nos blocos: se a cadência cai, a resistência sobe.")
    elif intenso:
        out.append("Escolhe para os blocos uma estrada segura, sem cruzamentos nem semáforos; uma subida ajuda a manter a potência.")
    if t.minutos >= 90:
        out.append("Come 30–60 g de hidratos por hora (barras, géis, bananas) e bebe a cada 15–20 min, desde o início.")
    elif intenso:
        out.append("Faz o treino com energia: come alguma coisa 1–3 h antes.")
    if t.tipo in ("vo2max", "anaerobio") or any(p.pct_medio >= 120 for p in passos):
        out.append("Não comeces o primeiro esforço forte demais: o objetivo é conseguir fazê-los todos com qualidade.")
    if t.tipo == "recuperacao":
        out.append("Resiste à tentação de acelerar: hoje, menos é mais.")
    return out
