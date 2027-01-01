"""Porque é que o plano mudou? (D-115)"""
from datetime import date, timedelta


def test_juntar_prova_regista_a_mudanca_com_o_motivo(cliente, atleta):
    assert cliente.get(f"/atletas/{atleta}/plano").json()["mudou"] is None       # plano novo: nada a explicar
    d = date.today() + timedelta(days=9)
    r = cliente.post(f"/atletas/{atleta}/provas", json={"nome": "Volta ao Oeste", "prioridade": "A", "data": d.isoformat()})
    assert r.status_code == 201
    m = cliente.get(f"/atletas/{atleta}/plano").json()["mudou"]
    assert m and m["motivo"] == "prova_nova" and "prova" in m["texto"] and m["mudancas"]
    assert any(x["data"] == d.isoformat() and x["depois"] and x["depois"]["papel"] == "prova" for x in m["mudancas"])
    h = cliente.get(f"/atletas/{atleta}/plano/historico").json()
    assert h[0]["motivo"] == "prova_nova"


def test_dias_indisponiveis_e_sem_mudanca_nao_regista(cliente, atleta):
    cliente.get(f"/atletas/{atleta}/plano")
    cliente.get(f"/atletas/{atleta}/plano")
    assert cliente.get(f"/atletas/{atleta}/plano/historico").json() == []
    pl = cliente.get(f"/atletas/{atleta}/plano").json()
    hoje = date.today().isoformat()
    dia = next(t["data"] for s in pl["semanas"] for t in s["treinos"] if t["data"] > hoje)
    cliente.put(f"/atletas/{atleta}/indisponiveis", json={"datas": [dia]})
    h = cliente.get(f"/atletas/{atleta}/plano/historico").json()
    assert h and h[0]["motivo"] == "indisponivel" and any(x["data"] == dia for x in h[0]["mudancas"])
