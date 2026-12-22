"""Subscrição paga com o Stripe, em modo de teste (D-085).

Fontes oficiais: github.com/stripe/openapi (spec3.json, versão 2026-09-30) e a biblioteca stripe-python
(assinatura dos webhooks: HMAC-SHA256 de "t.corpo", cabeçalho Stripe-Signature "t=…,v1=…", tolerância 300 s).
"""
import hashlib
import hmac
import json
import time
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.db import ContaDB
from app.main import criar_app
from conftest import PERFIL

SEGREDO = "whsec_teste"


class StripeFalso:
    def __init__(self):
        self.checkouts, self.portais, self.cancelados = [], [], []

    def criar_checkout(self, **kw):
        self.checkouts.append(kw)
        return {"id": "cs_1", "url": "https://checkout.stripe.com/c/pay/cs_1"}

    def criar_portal(self, cliente, voltar):
        self.portais.append((cliente, voltar))
        return {"url": "https://billing.stripe.com/p/session/1"}

    def preco(self, pid):
        return {"id": pid, "unit_amount": 999 if pid == "price_m" else 9990, "currency": "eur",
                "recurring": {"interval": "month" if pid == "price_m" else "year"}}

    def cancelar(self, subscricao):
        self.cancelados.append(subscricao)


def app(st=None, obrigatorio=True, **kw):
    st = st or StripeFalso()
    c = TestClient(criar_app("sqlite:///:memory:", admins=("treinador@teste.pt",), inscricao_aberta=True, stripe=st,
                             stripe_segredo_webhook=SEGREDO, precos_stripe={"mensal": "price_m", "anual": "price_a"},
                             pagamentos_obrigatorios=obrigatorio, url_site="https://wattwise.exemplo", **kw))
    return st, c


def conta(c, email="ana@exemplo.pt"):
    t = c.post("/contas", json={"email": email, "senha": "uma-senha-boa-123"}).json()["token"]
    h = {"Authorization": f"Bearer {t}"}
    aid = c.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}, headers=h).json()["id"]
    return h, aid


def envelhecer(c, email, dias):
    with c.app.state.sessoes() as s:
        k = s.query(ContaDB).filter_by(email=email).one()
        k.criada = datetime.now(timezone.utc) - timedelta(days=dias)
        s.commit()


def webhook(c, evento, segredo=SEGREDO, t=None):
    corpo = json.dumps(evento)
    t = t or int(time.time())
    sig = hmac.new(segredo.encode(), f"{t}.{corpo}".encode(), hashlib.sha256).hexdigest()
    return c.post("/pagamentos/stripe/webhook", content=corpo, headers={"Stripe-Signature": f"t={t},v1={sig}",
                                                                         "Content-Type": "application/json"})


def evento_sub(conta_id, estado="active", fim=None, cancelar=False, tipo="customer.subscription.updated"):
    fim = fim or int(time.time()) + 30 * 86400
    return {"id": "evt_1", "object": "event", "type": tipo, "data": {"object": {
        "id": "sub_1", "object": "subscription", "customer": "cus_1", "status": estado, "cancel_at_period_end": cancelar,
        "metadata": {"conta_id": str(conta_id)}, "items": {"data": [{"current_period_end": fim}]}}}}


def conta_id(c, h):
    with c.app.state.sessoes() as s:
        return s.query(ContaDB).filter_by(email=c.get("/eu", headers=h).json()["email"]).one().id


def test_14_dias_gratis_sem_cartao():
    _, c = app()
    h, aid = conta(c)
    a = c.get("/eu", headers=h).json()["acesso"]
    assert a["estado"] == "experiencia" and a["dias_restantes"] == 14 and a["obrigatorio"] is True
    assert c.get(f"/atletas/{aid}/hoje", headers=h).status_code == 200


def test_depois_dos_14_dias_o_treino_fica_bloqueado_mas_os_dados_nao():
    _, c = app()
    h, aid = conta(c)
    envelhecer(c, "ana@exemplo.pt", 15)
    assert c.get("/eu", headers=h).json()["acesso"]["estado"] == "expirada"
    for url in (f"/atletas/{aid}/hoje", f"/atletas/{aid}/plano", "/treinos"):
        r = c.get(url, headers=h)
        assert r.status_code == 402, url
    assert c.get(f"/atletas/{aid}", headers=h).status_code == 200          # perfil
    assert c.get(f"/atletas/{aid}/exportar", headers=h).status_code == 200  # portabilidade (RGPD)
    assert c.delete("/eu", headers=h).status_code == 204                    # apagar a conta


def test_sem_obrigatoriedade_nada_bloqueia():
    _, c = app(obrigatorio=False)
    h, aid = conta(c)
    envelhecer(c, "ana@exemplo.pt", 60)
    assert c.get(f"/atletas/{aid}/hoje", headers=h).status_code == 200
    assert c.get("/eu", headers=h).json()["acesso"]["obrigatorio"] is False


def test_administradores_e_isentos_nao_pagam():
    _, c = app(isentos=("filho@exemplo.pt",))
    for email in ("treinador@teste.pt", "filho@exemplo.pt"):
        h, aid = conta(c, email)
        envelhecer(c, email, 90)
        assert c.get("/eu", headers=h).json()["acesso"]["estado"] == "isento"
        assert c.get(f"/atletas/{aid}/hoje", headers=h).status_code == 200


def test_planos_com_precos_do_stripe():
    _, c = app()
    h, _ = conta(c)
    p = c.get("/pagamentos/planos", headers=h).json()
    assert p == [{"plano": "mensal", "valor": 9.99, "moeda": "eur", "intervalo": "month"},
                 {"plano": "anual", "valor": 99.9, "moeda": "eur", "intervalo": "year"}]


def test_subscrever_abre_o_checkout_e_respeita_os_dias_gratis():
    st, c = app()
    h, _ = conta(c)
    r = c.post("/pagamentos/subscrever", json={"plano": "anual"}, headers=h)
    assert r.json() == {"url": "https://checkout.stripe.com/c/pay/cs_1"}
    k = st.checkouts[0]
    assert k["preco"] == "price_a" and k["email"] == "ana@exemplo.pt" and k["conta_id"] == conta_id(c, h)
    assert k["sucesso"] == "https://wattwise.exemplo/?pagamento=sucesso" and k["cancelado"].endswith("?pagamento=cancelado")
    # ainda tem 14 dias: só paga quando acabarem
    assert abs(k["fim_experiencia"] - (time.time() + 14 * 86400)) < 120
    assert c.post("/pagamentos/subscrever", json={"plano": "semanal"}, headers=h).status_code == 422


def test_com_menos_de_48h_de_experiencia_paga_logo():
    st, c = app()
    h, _ = conta(c)
    envelhecer(c, "ana@exemplo.pt", 13)
    c.post("/pagamentos/subscrever", json={"plano": "mensal"}, headers=h)
    assert st.checkouts[0]["fim_experiencia"] is None


def test_webhook_ativa_e_cancela_a_subscricao():
    st, c = app()
    h, aid = conta(c)
    envelhecer(c, "ana@exemplo.pt", 20)
    cid = conta_id(c, h)
    assert webhook(c, evento_sub(cid, "active")).status_code == 200
    a = c.get("/eu", headers=h).json()["acesso"]
    assert a["estado"] == "ativa" and a["fim"] and a["renova"] is True
    assert c.get(f"/atletas/{aid}/hoje", headers=h).status_code == 200
    webhook(c, evento_sub(cid, "active", cancelar=True))
    assert c.get("/eu", headers=h).json()["acesso"]["renova"] is False
    webhook(c, evento_sub(cid, "canceled", tipo="customer.subscription.deleted"))
    assert c.get("/eu", headers=h).json()["acesso"]["estado"] == "expirada"
    webhook(c, evento_sub(cid, "past_due"))                   # pagamento em atraso: o Stripe tenta de novo, o acesso mantém-se
    assert c.get("/eu", headers=h).json()["acesso"]["estado"] == "ativa"
    webhook(c, evento_sub(cid, "unpaid"))
    assert c.get("/eu", headers=h).json()["acesso"]["estado"] == "expirada"


def test_webhook_com_assinatura_errada_ou_antiga_e_recusado():
    _, c = app()
    h, _ = conta(c)
    cid = conta_id(c, h)
    assert webhook(c, evento_sub(cid), segredo="whsec_outro").status_code == 400
    assert webhook(c, evento_sub(cid), t=int(time.time()) - 600).status_code == 400
    r = c.post("/pagamentos/stripe/webhook", content="{}", headers={"Content-Type": "application/json"})
    assert r.status_code == 400
    assert c.get("/eu", headers=h).json()["acesso"]["estado"] == "experiencia"


def test_gerir_subscricao_abre_o_portal():
    st, c = app()
    h, _ = conta(c)
    assert c.post("/pagamentos/gerir", headers=h).status_code == 409
    webhook(c, evento_sub(conta_id(c, h)))
    assert c.post("/pagamentos/gerir", headers=h).json()["url"].startswith("https://billing.stripe.com/")
    assert st.portais == [("cus_1", "https://wattwise.exemplo/")]


def test_apagar_a_conta_cancela_a_subscricao():
    st, c = app()
    h, _ = conta(c)
    webhook(c, evento_sub(conta_id(c, h)))
    c.delete("/eu", headers=h)
    assert st.cancelados == ["sub_1"]


def test_sem_stripe_configurado():
    c = TestClient(criar_app("sqlite:///:memory:", admins=(), inscricao_aberta=True))
    h, aid = conta(c)
    assert c.get("/eu", headers=h).json()["acesso"] == {"estado": "livre", "obrigatorio": False, "stripe": False,
                                                        "fim": None, "dias_restantes": None, "renova": None}
    assert c.post("/pagamentos/subscrever", json={"plano": "mensal"}, headers=h).status_code == 503


def test_formulario_como_o_stripe_espera():
    from app.pagamentos import formulario
    f = formulario({"mode": "subscription", "line_items": [{"price": "price_m", "quantity": 1}], "allow_promotion_codes": True,
                    "subscription_data": {"trial_end": None, "metadata": {"conta_id": "7"}}})
    assert f == [("mode", "subscription"), ("line_items[0][price]", "price_m"), ("line_items[0][quantity]", "1"),
                 ("allow_promotion_codes", "true"), ("subscription_data[metadata][conta_id]", "7")]


def test_assinatura_igual_a_da_biblioteca_oficial():
    # cabeçalho gerado como stripe-python WebhookSignature.generate_signature_header
    from app.pagamentos import ErroStripe, verificar_assinatura
    corpo, t = '{"id":"evt"}', 1_700_000_000
    sig = hmac.new(b"whsec_x", f"{t}.{corpo}".encode(), hashlib.sha256).hexdigest()
    verificar_assinatura(corpo.encode(), f"t={t},v1=errada,v1={sig}", "whsec_x", 300, agora=t + 10)
    try:
        verificar_assinatura(corpo.encode() + b" ", f"t={t},v1={sig}", "whsec_x", 300, agora=t)
        raise AssertionError("devia recusar")
    except ErroStripe:
        pass
