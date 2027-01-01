"""Prontidão automática (D-112): qualidade do sono e notificação com o treino ajustado."""
from datetime import date

from ww.config import carregar
from ww.motor import EstadoAtleta, Questionario, SinaisDia, avaliar
from ww.notificacao import mensagem_manha, motivo_curto
from ww.treinos import carregar as carregar_lib

CFG = carregar()
D = date(2027, 1, 4)


def test_sono_mau_e_um_sinal_e_conta_como_dado_de_sono():
    p, _ = avaliar(SinaisDia(D, sono_qualidade=CFG.motor.sono_qualidade_mau, questionario=Questionario(2, 2, 2, 4),
                             frescura=0.0), EstadoAtleta(), CFG)
    assert [s.codigo for s in p.sinais] == ["sono_mau"] and p.estado == "amarelo"
    assert "sono" not in p.em_falta
    p, _ = avaliar(SinaisDia(D, sono_qualidade=1, frescura=0.0), EstadoAtleta(), CFG)
    assert not p.sinais


def test_mapa_das_escalas_do_intervals():
    m = CFG.motor
    assert m.intervals_pior_mais_alto == [1, 3, 4, 5]       # 1 baixo … 4 extremo (cansaço, dores, stress)
    assert m.intervals_humor == [5, 4, 3, 1]                 # 1 ótimo … 4 mal-disposto
    assert m.intervals_pior_mais_alto[2] >= m.questionario_limiar_mau   # "alto" já é sinal
    assert m.intervals_humor[3] <= m.humor_limiar_mau                   # "mal-disposto" já é sinal


def test_notificacao_diz_que_o_treino_foi_ajustado_e_porque():
    t = carregar_lib()["resistencia"].com_duracao(45)
    m = mensagem_manha(t, papel="resistencia", regresso=None, falta_como_correu=False, cfg=CFG,
                       ajuste=motivo_curto(["vfc_abaixo", "sono_curto"]))
    assert "ajustado" in m.corpo and "VFC" in m.corpo and "sono" in m.corpo
    assert motivo_curto([]) is None
