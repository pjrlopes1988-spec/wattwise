"""Disciplinas no perfil e tipo de prova (D-104)."""
from datetime import date, timedelta


def test_outras_disciplinas_e_validacao(cliente, atleta):
    assert cliente.put(f"/atletas/{atleta}/dados", json={"disciplina": "cronoescalada"}).status_code == 200
    assert cliente.put(f"/atletas/{atleta}/dados", json={"outras_disciplinas": ["lua"]}).status_code == 422
    r = cliente.put(f"/atletas/{atleta}/dados", json={"disciplina": "estrada", "outras_disciplinas": ["btt_xco", "estrada"]})
    assert r.status_code == 200
    p = cliente.get(f"/atletas/{atleta}").json()["perfil"]
    assert p["disciplina"] == "estrada" and p["outras_disciplinas"] == ["btt_xco"]


def test_prova_com_tipo(cliente, atleta):
    d = (date.today() + timedelta(days=60)).isoformat()
    assert cliente.post(f"/atletas/{atleta}/provas", json={"nome": "X", "prioridade": "A", "data": d,
                                                          "disciplina": "patinagem"}).status_code == 422
    r = cliente.post(f"/atletas/{atleta}/provas", json={"nome": "XCO de Inverno", "prioridade": "A", "data": d,
                                                       "disciplina": "btt_xco"})
    assert r.status_code == 201 and r.json()["provas"][0]["disciplina"] == "btt_xco"
    plano = cliente.get(f"/atletas/{atleta}/plano").json()
    assert plano["semanas"]
