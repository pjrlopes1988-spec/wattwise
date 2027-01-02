"""Códigos de acesso grátis (D-123): o treinador cria um código; quem o usa na inscrição ou no Perfil não paga."""
from datetime import date, timedelta

from test_pagamentos import app as app_pag, conta, envelhecer, evento_sub, conta_id, webhook

ADMIN = "treinador@teste.pt"
SENHA = "uma-senha-boa-123"


def app(**kw):
    return app_pag(chave_cifra="segredo-teste", **kw)


def admin(c):
    t = c.post("/contas", json={"email": ADMIN, "senha": SENHA}).json()["token"]
    return {"Authorization": f"Bearer {t}"}


def criar(c, h, **corpo):
    r = c.post("/admin/codigos", json=corpo, headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def test_so_o_admin_cria_e_ve_codigos():
    _, c = app()
    h_atleta, _ = conta(c)
    assert c.post("/admin/codigos", json={}, headers=h_atleta).status_code == 403
    assert c.get("/admin/codigos", headers=h_atleta).status_code == 403
    h = admin(c)
    gerado = criar(c, h)
    assert len(gerado["codigo"]) == 8 and gerado["codigo"].isalnum() and gerado["codigo"].isupper()
    proprio = criar(c, h, codigo=" equipa 2027 ", maximo=10, valido_ate="2027-12-31")
    assert proprio["codigo"] == "EQUIPA2027" and proprio["maximo"] == 10 and proprio["usos"] == 0
    assert c.post("/admin/codigos", json={"codigo": "Equipa2027"}, headers=h).status_code == 409
    assert c.post("/admin/codigos", json={"codigo": "ab"}, headers=h).status_code == 422
    lista = c.get("/admin/codigos", headers=h).json()
    assert {x["codigo"] for x in lista} == {gerado["codigo"], "EQUIPA2027"}


def test_codigo_na_inscricao_da_acesso_gratis_para_sempre():
    _, c = app()
    criar(c, admin(c), codigo="EQUIPA2027")
    r = c.post("/contas", json={"email": "rui@exemplo.pt", "senha": SENHA, "codigo_gratis": "equipa2027"})
    assert r.status_code == 201
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    envelhecer(c, "rui@exemplo.pt", 400)
    a = c.get("/eu", headers=h).json()["acesso"]
    assert a["estado"] == "isento" and a["oferta"] is True
    # entrar outra vez: só email e palavra-passe
    assert c.post("/sessoes", json={"email": "rui@exemplo.pt", "senha": SENHA}).status_code == 200


def test_codigo_errado_na_inscricao_nao_cria_conta():
    _, c = app()
    r = c.post("/contas", json={"email": "rui@exemplo.pt", "senha": SENHA, "codigo_gratis": "NAOEXISTE"})
    assert r.status_code == 422 and "código" in r.json()["detail"]
    assert c.post("/sessoes", json={"email": "rui@exemplo.pt", "senha": SENHA}).status_code == 401


def test_codigo_gratis_tambem_serve_de_convite_na_fase_de_testes():
    from fastapi.testclient import TestClient
    from app.main import criar_app
    c = TestClient(criar_app("sqlite:///:memory:", admins=(ADMIN,), inscricao_aberta=False, codigo_convite="CONVITE-SECRETO",
                             chave_cifra="segredo-teste"))
    t = c.post("/contas", json={"email": ADMIN, "senha": SENHA, "codigo_convite": "CONVITE-SECRETO"}).json()["token"]
    criar(c, {"Authorization": f"Bearer {t}"}, codigo="EQUIPA2027")
    assert c.post("/contas", json={"email": "rui@exemplo.pt", "senha": SENHA}).status_code == 403
    assert c.post("/contas", json={"email": "rui@exemplo.pt", "senha": SENHA, "codigo_gratis": "EQUIPA2027"}).status_code == 201


def test_quem_ja_tem_conta_usa_o_codigo_no_perfil_e_e_avisado_se_pagava():
    _, c = app()
    criar(c, admin(c), codigo="EQUIPA2027")
    h, _ = conta(c)
    assert webhook(c, evento_sub(conta_id(c, h))).status_code == 200
    r = c.post("/eu/codigo", json={"codigo": "EQUIPA2027"}, headers=h)
    assert r.status_code == 200 and "cancela" in r.json()["aviso"].lower()
    assert c.get("/eu", headers=h).json()["acesso"]["estado"] == "isento"
    # usar outra vez não conta como novo uso
    assert c.post("/eu/codigo", json={"codigo": "EQUIPA2027"}, headers=h).status_code == 200
    assert c.get("/admin/codigos", headers=admin_h(c)).json()[0]["usos"] == 1


def admin_h(c):
    t = c.post("/sessoes", json={"email": ADMIN, "senha": SENHA}).json()["token"]
    return {"Authorization": f"Bearer {t}"}


def test_limite_de_pessoas_prazo_e_anular():
    st, c = app()
    h = admin(c)
    cheio = criar(c, h, codigo="DOIS", maximo=1)
    velho = criar(c, h, codigo="VELHO", valido_ate=(date.today() - timedelta(days=1)).isoformat())
    assert c.post("/contas", json={"email": "a@exemplo.pt", "senha": SENHA, "codigo_gratis": "DOIS"}).status_code == 201
    r = c.post("/contas", json={"email": "b@exemplo.pt", "senha": SENHA, "codigo_gratis": "DOIS"})
    assert r.status_code == 422 and "esgotado" in r.json()["detail"]
    r = c.post("/contas", json={"email": "b@exemplo.pt", "senha": SENHA, "codigo_gratis": "VELHO"})
    assert r.status_code == 422 and "prazo" in r.json()["detail"]
    novo = criar(c, h, codigo="NOVO")
    t = c.post("/contas", json={"email": "c@exemplo.pt", "senha": SENHA, "codigo_gratis": "NOVO"}).json()["token"]
    assert c.post(f"/admin/codigos/{novo['id']}/anular", headers=h).status_code == 200
    r = c.post("/contas", json={"email": "d@exemplo.pt", "senha": SENHA, "codigo_gratis": "NOVO"})
    assert r.status_code == 422 and "anulado" in r.json()["detail"]
    # quem já o usou mantém o acesso
    assert c.get("/eu", headers={"Authorization": f"Bearer {t}"}).json()["acesso"]["estado"] == "isento"
    assert velho["usos"] == 0 and cheio["maximo"] == 1


def test_retirar_a_isencao_da_14_dias_e_depois_paga():
    _, c = app()
    h = admin(c)
    cod = criar(c, h, codigo="EQUIPA2027")
    t = c.post("/contas", json={"email": "rui@exemplo.pt", "senha": SENHA, "codigo_gratis": "EQUIPA2027"}).json()["token"]
    hr = {"Authorization": f"Bearer {t}"}
    envelhecer(c, "rui@exemplo.pt", 100)
    pessoa = c.get("/admin/codigos", headers=h).json()[0]["pessoas"][0]
    assert pessoa["email"] == "rui@exemplo.pt" and pessoa["ativa"] is True
    assert c.post(f"/admin/isencoes/{pessoa['conta_id']}/retirar", headers=h).status_code == 200
    a = c.get("/eu", headers=hr).json()["acesso"]
    assert a["estado"] == "experiencia" and a["dias_restantes"] == 14
    lista = c.get("/admin/codigos", headers=h).json()[0]
    assert lista["usos"] == 1 and lista["pessoas"][0]["ativa"] is False and cod["id"] == lista["id"]


def test_tentativas_a_sorte_ficam_bloqueadas():
    _, c = app()
    criar(c, admin(c), codigo="EQUIPA2027")
    h, _ = conta(c)
    for i in range(5):
        assert c.post("/eu/codigo", json={"codigo": f"ERRADO{i}"}, headers=h).status_code == 422
    assert c.post("/eu/codigo", json={"codigo": "EQUIPA2027"}, headers=h).status_code == 429
    for i in range(5):
        c.post("/contas", json={"email": f"x{i}@exemplo.pt", "senha": SENHA, "codigo_gratis": f"MAU{i}"})
    r = c.post("/contas", json={"email": "y@exemplo.pt", "senha": SENHA, "codigo_gratis": "EQUIPA2027"})
    assert r.status_code == 429


def test_o_codigo_fica_guardado_cifrado():
    _, c = app()
    criar(c, admin(c), codigo="EQUIPA2027")
    from app.db import CodigoGratisDB
    with c.app.state.sessoes() as s:
        linha = s.query(CodigoGratisDB).one()
        assert "EQUIPA2027" not in (linha.codigo_cifrado + linha.codigo_hash)
