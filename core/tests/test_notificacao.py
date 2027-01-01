"""Texto da notificação de manhã (D-110)."""
from datetime import date

from ww.config import carregar
from ww.notificacao import hora_de_enviar, mensagem_manha
from ww.treinos import carregar as carregar_lib

CFG = carregar()
LIB = carregar_lib()


def test_dia_de_treino_com_nome_tipo_e_duracao():
    t = LIB["resistencia"].com_duracao(90)
    m = mensagem_manha(t, papel="resistencia", regresso=None, falta_como_correu=False, cfg=CFG)
    assert m.titulo.startswith("Hoje:") and t.nome in m.titulo
    assert "90 min" in m.corpo and "manhã" in m.corpo


def test_descanso_nao_envia_a_nao_ser_que_falte_o_como_correu():
    assert (mensagem_manha(None, papel=None, regresso=None, falta_como_correu=False, cfg=CFG) is None) \
        == (not CFG.notificacoes.enviar_no_descanso)
    m = mensagem_manha(None, papel=None, regresso=None, falta_como_correu=True, cfg=CFG)
    assert m is not None and "ontem" in m.corpo


def test_parado_nao_envia_e_regresso_avisa():
    t = LIB["resistencia"].com_duracao(45)
    assert mensagem_manha(t, papel="resistencia", regresso={"fase": "parado"}, falta_como_correu=False, cfg=CFG) is None
    m = mensagem_manha(t, papel="resistencia", regresso={"fase": "leve", "dia": 2, "total": 10}, falta_como_correu=False, cfg=CFG)
    assert "Regresso" in m.corpo and "2 de 10" in m.corpo


def test_prova():
    t = LIB["resistencia"].com_duracao(180)
    m = mensagem_manha(t, papel="prova", regresso=None, falta_como_correu=False, cfg=CFG)
    assert "prova" in m.titulo.lower()


def test_hora_de_enviar():
    n = CFG.notificacoes
    d = date(2027, 1, 4)
    assert hora_de_enviar("07:30", 7 * 60 + 30, d, None, CFG)
    assert not hora_de_enviar("07:30", 7 * 60 + 29, d, None, CFG)
    assert not hora_de_enviar("07:30", 7 * 60 + 40, d, d, CFG)                     # já enviada hoje
    assert not hora_de_enviar("07:30", 7 * 60 + 30 + n.janela_envio_min, d, None, CFG)   # servidor parado de manhã


def test_dia_1_lembra_o_resumo_do_mes():
    m = mensagem_manha(None, papel=None, regresso=None, falta_como_correu=False, cfg=CFG, resumo_mes="dezembro de 2026")
    assert m is not None and "resumo de dezembro de 2026" in m.corpo
