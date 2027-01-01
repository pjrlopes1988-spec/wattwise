"""Objetivo do atleta (D-117)."""
from datetime import date, timedelta


def test_mudar_objetivo_muda_o_plano_e_fica_registado(cliente, atleta):
    cliente.get(f"/atletas/{atleta}/plano")
    r = cliente.put(f"/atletas/{atleta}/preferencias", json={"objetivo": "recomecar"})
    assert r.status_code == 200
    a = cliente.get(f"/atletas/{atleta}").json()
    assert a["perfil"]["objetivo"]["tipo"] == "recomecar"
    pl = cliente.get(f"/atletas/{atleta}/plano").json()
    assert all(t["papel"] != "sessao_chave" for s in pl["semanas"][:3] for t in s["treinos"])
    h = cliente.get(f"/atletas/{atleta}/plano/historico").json()
    assert h and h[0]["motivo"] == "objetivo"


def test_objetivo_invalido_e_prova_sem_provas(cliente, atleta):
    assert cliente.put(f"/atletas/{atleta}/preferencias", json={"objetivo": "voar"}).status_code == 422
    assert cliente.put(f"/atletas/{atleta}/preferencias", json={"objetivo": "prova"}).status_code == 422
    d = (date.today() + timedelta(days=40)).isoformat()
    cliente.post(f"/atletas/{atleta}/provas", json={"nome": "Volta", "prioridade": "A", "data": d})
    assert cliente.put(f"/atletas/{atleta}/preferencias", json={"objetivo": "prova"}).status_code == 200


def test_inscricao_com_objetivo(cliente):
    from conftest import PERFIL
    r = cliente.post("/atletas", json={"perfil": {**PERFIL, "objetivo": {"tipo": "subir"}}, "consentimento_dados_saude": True})
    assert r.status_code == 201 and cliente.get(f"/atletas/{r.json()['id']}").json()["perfil"]["objetivo"]["tipo"] == "subir"
    r = cliente.post("/atletas", json={"perfil": {**PERFIL, "objetivo": {"tipo": "voar"}}, "consentimento_dados_saude": True})
    assert r.status_code in (409, 422)
