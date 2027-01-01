"""Regresso após paragem (D-106), FTP automático (D-107) e estagnação (D-108) no servidor."""
from datetime import date, datetime, time, timedelta, timezone

from fit_sintetico import gerar


def _esforco(cliente, atleta, d, w20, w_resto=150):
    """Volta de 60 min com 20 min fortes a meio."""
    pts = [(i, w20 if 1200 <= i < 2400 else w_resto, 150, 88) for i in range(3600)]
    inicio = datetime.combine(d, time(7, 0), tzinfo=timezone.utc)
    r = cliente.post(f"/atletas/{atleta}/atividades", files={"ficheiro": ("v.fit", gerar(pts, inicio))})
    assert r.status_code == 201, r.text


def test_paragem_tira_treinos_e_hoje_mostra_o_regresso(cliente, atleta):
    h = date.today()
    r = cliente.put(f"/atletas/{atleta}/paragem", json={"inicio": (h - timedelta(days=5)).isoformat(),
                                                        "fim": (h - timedelta(days=1)).isoformat(), "motivo": "doenca"})
    assert r.status_code == 200, r.text
    hoje = cliente.get(f"/atletas/{atleta}/hoje").json()
    assert hoje["regresso"]["fase"] == "leve" and hoje["regresso"]["dia"] == 1
    plano = cliente.get(f"/atletas/{atleta}/plano").json()
    t = {x["data"]: x for s in plano["semanas"] for x in s["treinos"]}
    if h.isoformat() in t:
        assert t[h.isoformat()]["opcoes"][0]["minutos"] <= 60
    assert cliente.get(f"/atletas/{atleta}").json()["perfil"]["paragem"]["motivo"] == "doenca"
    assert cliente.delete(f"/atletas/{atleta}/paragem").status_code == 200
    assert cliente.get(f"/atletas/{atleta}/hoje").json()["regresso"] is None


def test_paragem_validacao(cliente, atleta):
    h = date.today()
    mau = [{"inicio": h.isoformat(), "fim": (h - timedelta(days=2)).isoformat(), "motivo": "pausa"},
           {"inicio": h.isoformat(), "fim": h.isoformat(), "motivo": "preguiça"},
           {"inicio": (h - timedelta(days=200)).isoformat(), "fim": h.isoformat(), "motivo": "pausa"}]
    for corpo in mau:
        assert cliente.put(f"/atletas/{atleta}/paragem", json=corpo).status_code == 422


def test_proposta_de_ftp_aceitar(cliente, atleta):
    _esforco(cliente, atleta, date.today() - timedelta(days=1), 300)
    p = cliente.get(f"/atletas/{atleta}/hoje").json()["proposta_ftp"]
    assert p and p["tipo"] == "subida" and p["ftp_atual"] == 250 and p["ftp_proposto"] > 250
    r = cliente.post(f"/atletas/{atleta}/ftp/proposta", json={"aceitar": True})
    assert r.status_code == 200, r.text
    perfil = cliente.get(f"/atletas/{atleta}").json()["perfil"]
    assert perfil["ftp"] == {"valor": round(p["ftp_proposto"]), "fonte": "eftp"}
    assert perfil["historico_ftp"][0]["valor"] == 250              # as voltas antigas ficam com o FTP antigo
    assert cliente.get(f"/atletas/{atleta}/hoje").json()["proposta_ftp"] is None


def test_proposta_de_ftp_recusar_e_modo_manual(cliente, atleta):
    _esforco(cliente, atleta, date.today() - timedelta(days=1), 300)
    assert cliente.post(f"/atletas/{atleta}/ftp/proposta", json={"aceitar": False}).status_code == 200
    _esforco(cliente, atleta, date.today(), 305)
    assert cliente.get(f"/atletas/{atleta}/hoje").json()["proposta_ftp"] is None       # recusada há pouco
    assert cliente.get(f"/atletas/{atleta}").json()["perfil"]["ftp"]["valor"] == 250
    assert cliente.post(f"/atletas/{atleta}/ftp/proposta", json={"aceitar": True}).status_code == 404


def test_ftp_sem_esforcos_recentes_pede_teste_que_entra_na_proxima_semana(cliente, atleta):
    """D-120: nunca desce o FTP às cegas; aceitar marca um teste na semana seguinte."""
    _esforco(cliente, atleta, date.today() - timedelta(days=50), 200)
    p = cliente.get(f"/atletas/{atleta}/hoje").json()["proposta_ftp"]
    assert p and p["tipo"] == "teste" and p["motivo"] == "ftp_desatualizado" and p["ftp_proposto"] == 250
    r = cliente.post(f"/atletas/{atleta}/ftp/proposta", json={"aceitar": True})
    assert r.status_code == 200, r.text
    seg = date.fromisoformat(r.json()["teste_em"])
    assert seg.weekday() == 0 and seg > date.today()
    assert cliente.get(f"/atletas/{atleta}").json()["perfil"]["ftp"]["valor"] == 250     # o FTP não mudou
    plano = cliente.get(f"/atletas/{atleta}/plano").json()
    semana = [t for s in plano["semanas"] for t in s["treinos"] if seg <= date.fromisoformat(t["data"]) < seg + timedelta(days=7)]
    assert any(t["papel"] == "teste" for t in semana)
