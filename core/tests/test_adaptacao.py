"""A dificuldade ajusta-se ao que o atleta consegue (D-103): cada sessão de qualidade é classificada
(fácil, bem, duro, falhou) pelos intervalos e pelo "como correu?", e cada tipo de treino tem o seu ajuste."""
from datetime import date, timedelta

from ww.adaptacao import ajustes_por_tipo, classificar_sessao
from ww.config import carregar

CFG = carregar()
D = date(2027, 1, 4)


def test_classificar_pelos_intervalos_e_pela_sensacao():
    assert classificar_sessao(4, 4, 0, 4, CFG) == "facil"
    assert classificar_sessao(4, 4, 0, 6, CFG) == "bem"
    assert classificar_sessao(4, 4, 0, None, CFG) == "bem"        # sem resposta: só os intervalos
    assert classificar_sessao(4, 4, 0, 8, CFG) == "duro"
    assert classificar_sessao(3, 4, 0, 6, CFG) == "duro"            # 75 % no alvo
    assert classificar_sessao(1, 4, 0, 6, CFG) == "falhou"
    assert classificar_sessao(4, 4, 0, 10, CFG) == "falhou"         # no limite
    assert classificar_sessao(2, 4, 1, 6, CFG) == "falhou"          # intervalo não feito


def test_sem_potencia_vale_a_sensacao_e_sem_nada_nao_conta():
    assert classificar_sessao(0, 0, 0, 3, CFG) == "facil"
    assert classificar_sessao(0, 0, 0, 9, CFG) == "falhou"
    assert classificar_sessao(0, 0, 0, None, CFG) is None


def test_outro_treino_completamente_diferente_nao_conta():
    assert classificar_sessao(0, 4, 4, 6, CFG) is None              # nenhum intervalo encontrado


def _h(*xs):
    return [(D + timedelta(days=i), t, r) for i, (t, r) in enumerate(xs)]


def test_duas_falhadas_seguidas_descem_um_nivel():
    aj, ev = ajustes_por_tipo(_h(("vo2max", "falhou"), ("vo2max", "duro")), CFG)
    assert aj == {"vo2max": -1} and ev[-1].delta == -1 and ev[-1].tipo == "vo2max"


def test_uma_falhada_isolada_nao_muda():
    aj, _ = ajustes_por_tipo(_h(("vo2max", "falhou"), ("vo2max", "bem"), ("vo2max", "falhou")), CFG)
    assert aj.get("vo2max", 0) == 0


def test_faceis_ou_bons_seguidos_sobem():
    assert ajustes_por_tipo(_h(("sweetspot", "facil"), ("sweetspot", "facil")), CFG)[0] == {"sweetspot": 1}
    assert ajustes_por_tipo(_h(("limiar", "bem"), ("limiar", "facil"), ("limiar", "bem")), CFG)[0] == {"limiar": 1}


def test_cada_tipo_e_independente_e_recomeca_depois_de_ajustar():
    h = _h(("vo2max", "falhou"), ("sweetspot", "facil"), ("vo2max", "falhou"), ("sweetspot", "facil"),
           ("vo2max", "falhou"))                                    # 3.ª falhada: conta de novo a partir de 1
    aj, ev = ajustes_por_tipo(h, CFG)
    assert aj == {"vo2max": -1, "sweetspot": 1} and len(ev) == 2


def test_limites():
    h = _h(*[("vo2max", "falhou")] * 12)
    assert ajustes_por_tipo(h, CFG)[0]["vo2max"] == CFG.adaptacao.ajuste_min
    h = _h(*[("tempo", "facil")] * 12)
    assert ajustes_por_tipo(h, CFG)[0]["tempo"] == CFG.adaptacao.ajuste_max


def test_o_plano_usa_o_ajuste_do_tipo():
    from cenarios import CENARIOS, HOJE, INICIO
    from ww.perfil import completar
    from ww.plano import gerar
    from ww.treinos import carregar as carregar_lib
    lib = carregar_lib()
    a = completar(CENARIOS["avancado_com_tudo_ftp"], HOJE, CFG)

    def difs(p, tipo):
        return [t.opcoes()[next(iter(t.opcoes()))].dificuldade for t in p.treinos() if t.papel == "sessao_chave"
                and next(iter(t.opcoes().values())).tipo == tipo]

    base = gerar(a, lib, CFG, inicio=INICIO)
    tipos = {next(iter(t.opcoes().values())).tipo for t in base.treinos() if t.papel == "sessao_chave"}
    tipo = next(x for x in ("sweetspot", "limiar", "vo2max", "tempo") if x in tipos)
    menos = gerar(a, lib, CFG, inicio=INICIO, ajustes={tipo: -2})
    assert sum(difs(menos, tipo)) < sum(difs(base, tipo))
    assert all(x <= y for x, y in zip(difs(menos, tipo), difs(base, tipo)))
    outros = [x for x in tipos if x != tipo]
    for o in outros:                                              # os outros tipos não mudam
        assert difs(menos, o) == difs(base, o)
