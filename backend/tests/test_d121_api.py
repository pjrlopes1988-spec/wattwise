"""D-121: FC observada, carga aproximada, aviso potência vs FC, eFTP em intervalo, sono habitual."""
from datetime import date, datetime, time, timedelta, timezone

from conftest import PERFIL
from fit_sintetico import gerar


def _volta(cliente, atleta, d, pot, fc, seg=3600):
    inicio = datetime.combine(d, time(8, 0), tzinfo=timezone.utc)
    pts = [(i, pot(i) if callable(pot) else pot, fc(i) if callable(fc) else fc, 88) for i in range(seg)]
    r = cliente.post(f"/atletas/{atleta}/atividades", files={"ficheiro": ("v.fit", gerar(pts, inicio))})
    assert r.status_code == 201, r.text
    return r.json()


def _criar(cliente, **mudar):
    perfil = {**PERFIL, **mudar}
    return cliente.post("/atletas", json={"perfil": perfil, "consentimento_dados_saude": True}).json()["id"]


def test_fc_max_estimada_da_lugar_a_observada_e_avisa(cliente):
    aid = _criar(cliente, fc_max=None, fc_limiar=None)
    _volta(cliente, aid, date.today() - timedelta(days=1), 200, lambda i: 150 + (i // 120))   # sobe até 179
    a = cliente.get(f"/atletas/{aid}").json()["perfil"]
    assert a["fc_max"] == {"valor": 179, "fonte": "estimado"}      # Tanaka p/ 41 anos; 179 vistos não é mais alto
    _volta(cliente, aid, date.today(), 220, lambda i: 150 + min(44, i // 60))            # chega a 194
    a = cliente.get(f"/atletas/{aid}").json()["perfil"]
    assert a["fc_max"] == {"valor": 194.0, "fonte": "dispositivo"}
    h = cliente.get(f"/atletas/{aid}/hoje").json()
    assert h["aviso_fc"]["mudancas"] == [{"campo": "fc_max", "de": 179, "para": 194}]


def test_fc_do_atleta_nunca_e_mudada(cliente, atleta):
    _volta(cliente, atleta, date.today(), 220, lambda i: 150 + min(44, i // 60))           # 194 > 185 do atleta
    assert cliente.get(f"/atletas/{atleta}").json()["perfil"]["fc_max"] == {"valor": 185, "fonte": "atleta"}


def test_fc_de_repouso_medida_substitui_a_estimada(cliente):
    aid = _criar(cliente, fc_repouso=None)
    for i in range(8):
        d = (date.today() - timedelta(days=i)).isoformat()
        cliente.post(f"/atletas/{aid}/manha", json={"data": d, "fc_repouso": 46})
    _volta(cliente, aid, date.today(), 200, 140)
    assert cliente.get(f"/atletas/{aid}").json()["perfil"]["fc_repouso"] == {"valor": 46.0, "fonte": "dispositivo"}


def test_volta_com_fc_alta_para_a_potencia_avisa(cliente, atleta):
    _volta(cliente, atleta, date.today(), 150, 175, seg=5400)    # potência fácil (IF 0,6), FC perto do limiar
    f = cliente.get(f"/atletas/{atleta}/hoje").json()["feitas"][0]
    assert f["carga_fc"] > f["carga"] and f["aviso_fc"] is True and f["carga_aproximada"] is None


def test_progresso_eftp_em_intervalo_e_incerteza_com_ftp_estimado(cliente):
    aid = _criar(cliente, ftp=None)
    for k in range(3):
        _volta(cliente, aid, date.today() - timedelta(days=k), lambda i: 280 if 1200 <= i < 2400 else 160, 150)
    p = cliente.get(f"/atletas/{aid}/progresso").json()
    if p["eftp"]:
        lo, hi = p["eftp_faixa"]
        assert lo < p["eftp"] < hi
    assert p["incerteza_condicao_pct"] and p["incerteza_condicao_pct"] > 3
    f = cliente.get(f"/atletas/{aid}/hoje").json()["feitas"][0]
    assert f["carga_aproximada"] == "ftp_estimado"


def test_noite_bem_abaixo_do_habitual_da_sinal(cliente, atleta):
    for i in range(1, 15):
        cliente.post(f"/atletas/{atleta}/manha", json={"data": (date.today() - timedelta(days=i)).isoformat(), "sono_h": 8.0})
    cliente.post(f"/atletas/{atleta}/manha", json={"data": date.today().isoformat(), "sono_h": 6.3})
    h = cliente.get(f"/atletas/{atleta}/hoje").json()
    assert any(x["codigo"] == "sono_curto" for x in h["sinais"])


def test_fc_repouso_atualiza_logo_apos_a_manha(cliente):
    aid = _criar(cliente, fc_repouso=None)
    for i in range(7):
        cliente.post(f"/atletas/{aid}/manha", json={"data": (date.today() - timedelta(days=i)).isoformat(), "fc_repouso": 47})
    assert cliente.get(f"/atletas/{aid}").json()["perfil"]["fc_repouso"] == {"valor": 47.0, "fonte": "dispositivo"}


def test_notas_da_semana_em_linguagem_simples_e_sem_aviso_antes_do_plano(cliente, atleta):
    _volta(cliente, atleta, date.today() - timedelta(days=1), 200, 140)   # antes do plano existir? só se for antes do início
    p = cliente.get(f"/atletas/{atleta}/plano").json()
    for s in p["semanas"]:
        assert all("sessões-chave" not in n and "rampa" not in n for n in s["notas_atleta"])
    ini = date.fromisoformat(p["inicio"])
    assert all(date.fromisoformat(d) >= ini for d, c in p["cumprimento"].items() if c)
