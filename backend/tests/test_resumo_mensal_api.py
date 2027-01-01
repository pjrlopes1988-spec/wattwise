"""Resumo mensal no servidor (D-111)."""
from datetime import date, datetime, time, timedelta, timezone

from fit_sintetico import gerar


def _volta(cliente, atleta, d, w=200, minutos=60):
    pts = [(i, w, 140, 88) for i in range(minutos * 60)]
    r = cliente.post(f"/atletas/{atleta}/atividades",
                     files={"ficheiro": ("v.fit", gerar(pts, datetime.combine(d, time(7, 0), tzinfo=timezone.utc)))})
    assert r.status_code == 201, r.text


def test_resumo_do_mes_e_lista_de_meses(cliente, atleta):
    h = date.today()
    ini = h.replace(day=1)
    ant = (ini - timedelta(days=1)).replace(day=1)
    _volta(cliente, atleta, ant + timedelta(days=2), 200)
    _volta(cliente, atleta, ini, 230, 90)
    r = cliente.get(f"/atletas/{atleta}/resumo-mensal", params={"mes": ini.strftime("%Y-%m")})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["mes"] == ini.strftime("%Y-%m") and j["em_curso"] is True
    assert j["voltas"] == 1 and j["horas"] == 1.5 and j["anterior"]["voltas"] == 1
    assert any(x["duracao_s"] == 1200 for x in j["recordes"])
    assert len(j["meses"]) == 6 and j["meses"][0] == ini.strftime("%Y-%m")
    assert "nome" in j and j["nome"].endswith(str(ini.year))
    # por defeito: o último mês completo
    assert cliente.get(f"/atletas/{atleta}/resumo-mensal").json()["mes"] == ant.strftime("%Y-%m")
    assert cliente.get(f"/atletas/{atleta}/resumo-mensal", params={"mes": "2020-13"}).status_code == 422
    assert cliente.get(f"/atletas/{atleta}/resumo-mensal", params={"mes": "2015-01"}).status_code == 422
