"""Força e mobilidade (D-114): ativar, ver no plano e no Hoje, ajustar à prontidão, marcar feito."""
from datetime import date, timedelta

from app.db import BemEstarDB


def _dias_forca(cliente, atleta):
    return cliente.get(f"/atletas/{atleta}/plano").json()["forca"]


def test_ativar_forca_aparece_no_plano_e_no_hoje(cliente, atleta):
    assert _dias_forca(cliente, atleta) == {}
    h = cliente.get(f"/atletas/{atleta}/hoje").json()
    assert h["forca"] is None and h["mobilidade"]["exercicios"]          # a mobilidade vem ligada por defeito
    r = cliente.put(f"/atletas/{atleta}/forca", json={"local": "casa", "mobilidade": True})
    assert r.status_code == 200
    f = _dias_forca(cliente, atleta)
    assert f and all(v["bloco"] == "adaptacao" for d, v in f.items() if d < (date.today() + timedelta(days=7)).isoformat())
    dia = min(f)
    h = cliente.get(f"/atletas/{atleta}/hoje", params={"data": dia}).json()
    assert h["forca"]["local"] == "casa" and h["forca"]["exercicios"]
    assert cliente.put(f"/atletas/{atleta}/forca", json={"local": "piscina", "mobilidade": True}).status_code == 422


def test_dia_vermelho_tira_a_forca_e_feito_fica_guardado(cliente, atleta):
    cliente.put(f"/atletas/{atleta}/forca", json={"local": "ginasio", "mobilidade": True})
    dia = date.fromisoformat(min(_dias_forca(cliente, atleta)))
    with cliente.app.state.sessoes() as s:
        s.add(BemEstarDB(atleta_id=atleta, data=dia, dados={"cansaco": 5, "dores": 5, "stress": 5, "humor": 1}))
        s.commit()
    h = cliente.get(f"/atletas/{atleta}/hoje", params={"data": dia.isoformat()}).json()
    assert h["estado"] == "vermelho" and h["forca"] is None and h["forca_adiada"]
    r = cliente.post(f"/atletas/{atleta}/forca/feito", json={"data": dia.isoformat(), "tipo": "mobilidade", "feito": True})
    assert r.status_code == 200
    h = cliente.get(f"/atletas/{atleta}/hoje", params={"data": dia.isoformat()}).json()
    assert h["mobilidade"]["feito"] is True
    cliente.put(f"/atletas/{atleta}/forca", json={"local": None, "mobilidade": False})
    h = cliente.get(f"/atletas/{atleta}/hoje").json()
    assert h["forca"] is None and h["mobilidade"] is None and _dias_forca(cliente, atleta) == {}
