"""O treino que o atleta fez no dia aparece no Hoje e no Calendário, mesmo que não seja o planeado (D-099)."""
from datetime import date, datetime, time, timezone

from fit_sintetico import gerar


def _volta_de_hoje(cliente, atleta, segundos=8700):
    inicio = datetime.combine(date.today(), time(8, 0), tzinfo=timezone.utc)
    fit = gerar([(i, 180, 140, 88) for i in range(segundos)], inicio)
    r = cliente.post(f"/atletas/{atleta}/atividades", files={"ficheiro": ("v.fit", fit)})
    assert r.status_code == 201, r.text
    return r.json()


def test_hoje_mostra_a_volta_feita(cliente, atleta):
    assert cliente.get(f"/atletas/{atleta}/hoje").json()["feitas"] == []
    v = _volta_de_hoje(cliente, atleta)
    f = cliente.get(f"/atletas/{atleta}/hoje").json()["feitas"]
    assert len(f) == 1
    assert f[0]["minutos"] == 145 and f[0]["carga"] == round(v["carga"]) and f[0]["potencia_media"] == 180
    assert f[0]["fc_media"] == 140 and f[0]["origem"] == "ficheiro"


def test_calendario_mostra_as_voltas_por_dia(cliente, atleta):
    _volta_de_hoje(cliente, atleta)
    p = cliente.get(f"/atletas/{atleta}/plano").json()
    assert [x["minutos"] for x in p["feitas"][date.today().isoformat()]] == [145]


# ------------------------------------------------------------ comparação com o planeado (D-100)
def _cfg_carga(j):
    return j["treino"]["opcoes"][0]["carga"] if j["treino"] else 0


def test_hoje_compara_o_feito_com_o_planeado(cliente, atleta):
    assert cliente.get(f"/atletas/{atleta}/hoje").json()["cumprimento"] is None
    v = _volta_de_hoje(cliente, atleta)                       # 2h25 leves: carga bem acima de um treino curto
    j = cliente.get(f"/atletas/{atleta}/hoje").json()
    c = j["cumprimento"]
    assert c["carga_feita"] == round(v["carga"]) and c["carga_planeada"] == round(_cfg_carga(j))
    from ww.config import carregar
    lim = carregar().cumprimento
    esperado = ("treinou_no_descanso" if not j["treino"] else
                "acima" if v["carga"] > lim.acima_de * _cfg_carga(j) else
                "aquem" if v["carga"] < lim.aquem_abaixo_de * _cfg_carga(j) else "cumprido")
    assert c["codigo"] == esperado


def test_volta_curta_fica_aquem(cliente, atleta):
    j = cliente.get(f"/atletas/{atleta}/hoje").json()
    if not j["treino"]:
        return
    _volta_de_hoje(cliente, atleta, segundos=600)             # 10 min
    assert cliente.get(f"/atletas/{atleta}/hoje").json()["cumprimento"]["codigo"] == "aquem"


def test_calendario_traz_a_comparacao_por_dia(cliente, atleta):
    _volta_de_hoje(cliente, atleta)
    hoje_j = cliente.get(f"/atletas/{atleta}/hoje").json()
    p = cliente.get(f"/atletas/{atleta}/plano").json()
    assert p["cumprimento"][date.today().isoformat()] == hoje_j["cumprimento"]
