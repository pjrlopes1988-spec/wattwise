"""Contas: cada pessoa inscreve-se, entra e vê só os seus dados (D-078)."""

from fastapi.testclient import TestClient

from app.contas import confirmar_senha, resumir_senha
from app.main import criar_app
from conftest import PERFIL

SENHA = "uma-senha-boa-123"


def app_novo(**kw) -> TestClient:
    return TestClient(criar_app("sqlite:///:memory:", admins=("admin@wattwise.pt",), **kw))


def inscrever(c: TestClient, email: str, senha: str = SENHA, **extra) -> str:
    r = c.post("/contas", json={"email": email, "senha": senha, **extra})
    assert r.status_code == 201, r.text
    return r.json()["token"]


def cab(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def criar_atleta(c: TestClient, token: str) -> int:
    r = c.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}, headers=cab(token))
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_resumo_da_senha_nao_guarda_a_senha():
    h = resumir_senha(SENHA)
    assert SENHA not in h and h.startswith("scrypt$")
    assert confirmar_senha(SENHA, h) and not confirmar_senha("outra-senha-qualquer", h)
    assert resumir_senha(SENHA) != h          # sal diferente em cada resumo


def test_inscricao_e_entrada():
    c = app_novo()
    t = inscrever(c, "Ana@Exemplo.pt ")
    eu = c.get("/eu", headers=cab(t)).json()
    assert {k: v for k, v in eu.items() if k != "acesso"} == {"email": "ana@exemplo.pt", "atleta_id": None, "admin": False, "intervals_oauth": False}
    assert eu["acesso"]["estado"] == "livre"
    r = c.post("/sessoes", json={"email": "ana@exemplo.pt", "senha": SENHA})
    assert r.status_code == 200 and r.json()["token"] != t
    assert c.get("/eu", headers=cab(r.json()["token"])).status_code == 200


def test_inscricao_recusada():
    c = app_novo()
    assert c.post("/contas", json={"email": "ana@exemplo.pt", "senha": "curta"}).status_code == 422
    assert c.post("/contas", json={"email": "nao-e-email", "senha": SENHA}).status_code == 422
    inscrever(c, "ana@exemplo.pt")
    assert c.post("/contas", json={"email": "ANA@exemplo.pt", "senha": SENHA}).status_code == 409


def test_entrada_errada_nao_diz_se_o_email_existe():
    c = app_novo()
    inscrever(c, "ana@exemplo.pt")
    a = c.post("/sessoes", json={"email": "ana@exemplo.pt", "senha": "senha-errada-123"})
    b = c.post("/sessoes", json={"email": "ninguem@exemplo.pt", "senha": "senha-errada-123"})
    assert a.status_code == b.status_code == 401 and a.json() == b.json()


def test_sem_sessao_nao_ha_dados():
    c = app_novo()
    t = inscrever(c, "ana@exemplo.pt")
    aid = criar_atleta(c, t)
    assert c.get("/eu").status_code == 401
    assert c.get(f"/atletas/{aid}/hoje").status_code == 401
    assert c.get(f"/atletas/{aid}/hoje", headers=cab("codigo-inventado")).status_code == 401
    assert c.get("/saude").status_code == 200


def test_cada_pessoa_ve_so_os_seus_dados():
    c = app_novo()
    ta, tb = inscrever(c, "ana@exemplo.pt"), inscrever(c, "rui@exemplo.pt")
    a = criar_atleta(c, ta)
    assert c.get("/eu", headers=cab(ta)).json()["atleta_id"] == a
    assert c.get(f"/atletas/{a}/hoje", headers=cab(ta)).status_code == 200
    for metodo, caminho in (("get", f"/atletas/{a}"), ("get", f"/atletas/{a}/hoje"), ("get", f"/atletas/{a}/plano"),
                            ("get", f"/atletas/{a}/exportar"), ("delete", f"/atletas/{a}")):
        assert getattr(c, metodo)(caminho, headers=cab(tb)).status_code == 403, caminho


def test_uma_conta_um_atleta():
    c = app_novo()
    t = inscrever(c, "ana@exemplo.pt")
    criar_atleta(c, t)
    r = c.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}, headers=cab(t))
    assert r.status_code == 409


def test_area_do_treinador_so_para_administradores():
    c = app_novo()
    t = inscrever(c, "ana@exemplo.pt")
    aid = criar_atleta(c, t)
    assert c.get("/treinador/atletas", headers=cab(t)).status_code == 403
    assert c.get("/intervals/atletas", headers=cab(t)).status_code == 403
    assert c.put(f"/atletas/{aid}/intervals", json={"atleta_intervals": "i1"}, headers=cab(t)).status_code == 403
    adm = inscrever(c, "admin@wattwise.pt")
    assert c.get("/eu", headers=cab(adm)).json()["admin"] is True
    assert c.get(f"/atletas/{aid}", headers=cab(adm)).status_code == 200


def test_sair_fecha_a_sessao():
    c = app_novo()
    t = inscrever(c, "ana@exemplo.pt")
    assert c.delete("/sessoes", headers=cab(t)).status_code == 204
    assert c.get("/eu", headers=cab(t)).status_code == 401


def test_codigo_de_convite():
    c = app_novo(codigo_convite="ciclismo2027")
    assert c.post("/contas", json={"email": "ana@exemplo.pt", "senha": SENHA}).status_code == 403
    assert c.post("/contas", json={"email": "ana@exemplo.pt", "senha": SENHA, "codigo_convite": "errado"}).status_code == 403
    inscrever(c, "ana@exemplo.pt", codigo_convite="ciclismo2027")


def test_apagar_conta_apaga_tudo():
    c = app_novo()
    t = inscrever(c, "ana@exemplo.pt")
    criar_atleta(c, t)
    assert c.delete("/eu", headers=cab(t)).status_code == 204
    assert c.get("/eu", headers=cab(t)).status_code == 401
    assert c.post("/sessoes", json={"email": "ana@exemplo.pt", "senha": SENHA}).status_code == 401
    inscrever(c, "ana@exemplo.pt")            # o email fica livre outra vez


def test_inscricao_fechada_por_defeito():
    c = app_novo(inscricao_aberta=False)
    assert c.post("/contas", json={"email": "ana@exemplo.pt", "senha": SENHA}).status_code == 403
    c = app_novo(inscricao_aberta=False, codigo_convite="ciclismo2027")
    inscrever(c, "ana@exemplo.pt", codigo_convite="ciclismo2027")


def test_bloqueio_depois_de_muitas_tentativas_erradas():
    c = app_novo()
    inscrever(c, "ana@exemplo.pt")
    for _ in range(5):
        assert c.post("/sessoes", json={"email": "ana@exemplo.pt", "senha": "errada-errada-1"}).status_code == 401
    r = c.post("/sessoes", json={"email": "ana@exemplo.pt", "senha": SENHA})
    assert r.status_code == 429               # nem a certa entra durante o bloqueio
    assert c.post("/sessoes", json={"email": "rui@exemplo.pt", "senha": SENHA}).status_code == 401   # outros emails não


def test_recuperar_palavra_passe_por_email():
    enviados = []
    c = app_novo(enviar_email=lambda para, assunto, texto: enviados.append((para, assunto, texto)))
    antiga = inscrever(c, "ana@exemplo.pt")
    assert c.post("/senha/recuperar", json={"email": "ninguem@exemplo.pt"}).status_code == 202   # não revela se existe
    assert enviados == []
    assert c.post("/senha/recuperar", json={"email": "ANA@exemplo.pt"}).status_code == 202
    assert len(enviados) == 1 and enviados[0][0] == "ana@exemplo.pt"
    import re
    codigo = re.search(r"recuperar=([\w-]+)", enviados[0][2]).group(1)
    assert c.post("/senha/nova", json={"codigo": codigo, "senha": "curta"}).status_code == 422
    r = c.post("/senha/nova", json={"codigo": codigo, "senha": "nova-senha-boa-456"})
    assert r.status_code == 200 and c.get("/eu", headers=cab(r.json()["token"])).status_code == 200
    assert c.get("/eu", headers=cab(antiga)).status_code == 401          # sessões antigas terminam
    assert c.post("/senha/nova", json={"codigo": codigo, "senha": "outra-senha-boa-7"}).status_code == 400   # só uma vez
    assert c.post("/sessoes", json={"email": "ana@exemplo.pt", "senha": "nova-senha-boa-456"}).status_code == 200


def test_recuperacao_sem_email_configurado():
    c = app_novo()
    inscrever(c, "ana@exemplo.pt")
    assert c.post("/senha/recuperar", json={"email": "ana@exemplo.pt"}).status_code == 503


def test_email_de_teste_so_para_admin_e_mostra_o_erro():
    import smtplib
    enviados = []
    c = app_novo(enviar_email=lambda para, assunto, texto: enviados.append((para, assunto, texto)))
    atleta = inscrever(c, "ana@exemplo.pt")
    assert c.post("/admin/email/teste", headers=cab(atleta)).status_code == 403
    admin = inscrever(c, "admin@wattwise.pt")
    r = c.post("/admin/email/teste", headers=cab(admin))
    assert r.status_code == 200 and r.json()["ok"] is True and r.json()["para"] == "admin@wattwise.pt"
    assert enviados[0][0] == "admin@wattwise.pt" and "teste" in enviados[0][1].lower()

    def falha(para, assunto, texto):
        raise smtplib.SMTPAuthenticationError(535, b"Authentication failed")
    c2 = app_novo(enviar_email=falha)
    admin2 = inscrever(c2, "admin@wattwise.pt")
    r = c2.post("/admin/email/teste", headers=cab(admin2))
    assert r.status_code == 200 and r.json()["ok"] is False
    assert "SMTP_UTILIZADOR" in r.json()["dica"] and "535" in r.json()["erro"]


def test_email_de_teste_sem_smtp_configurado(monkeypatch):
    monkeypatch.delenv("WATTWISE_SMTP_HOST", raising=False)
    c = app_novo()
    admin = inscrever(c, "admin@wattwise.pt")
    r = c.post("/admin/email/teste", headers=cab(admin))
    assert r.status_code == 503 and "WATTWISE_SMTP_HOST" in r.json()["detail"]


def test_smtp_porta_465_usa_ligacao_cifrada_direta(monkeypatch):
    import smtplib
    from app.contas import enviador_smtp
    usados = []

    class Falso:
        def __init__(self, host, porta, **kw): usados.append((type(self).__name__, porta))
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def starttls(self, **kw): usados.append("starttls")
        def login(self, u, s): usados.append("login")
        def send_message(self, m): usados.append("enviado")

    class SSL(Falso): pass
    monkeypatch.setattr(smtplib, "SMTP", Falso)
    monkeypatch.setattr(smtplib, "SMTP_SSL", SSL)
    for k, v in {"WATTWISE_SMTP_HOST": "smtp.exemplo.pt", "WATTWISE_EMAIL_DE": "W <a@exemplo.pt>",
                 "WATTWISE_SMTP_UTILIZADOR": "u", "WATTWISE_SMTP_SENHA": "s", "WATTWISE_SMTP_PORTA": "465"}.items():
        monkeypatch.setenv(k, v)
    enviador_smtp()("b@exemplo.pt", "x", "y")
    assert usados == [("SSL", 465), "login", "enviado"]
    usados.clear()
    monkeypatch.setenv("WATTWISE_SMTP_PORTA", "587")
    enviador_smtp()("b@exemplo.pt", "x", "y")
    assert usados == [("Falso", 587), "starttls", "login", "enviado"]


def test_email_sai_com_data_e_identificador_do_dominio(monkeypatch):
    import smtplib
    from app.contas import enviador_smtp
    mensagens = []

    class Falso:
        def __init__(self, *a, **kw): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def starttls(self, **kw): pass
        def login(self, u, s): pass
        def send_message(self, m): mensagens.append(m)

    monkeypatch.setattr(smtplib, "SMTP", Falso)
    monkeypatch.setenv("WATTWISE_SMTP_HOST", "smtp.exemplo.pt")
    monkeypatch.setenv("WATTWISE_EMAIL_DE", "Wattwise <nao-responder@exemplo.pt>")
    monkeypatch.delenv("WATTWISE_SMTP_PORTA", raising=False)
    enviador_smtp()("b@exemplo.pt", "x", "y")
    m = mensagens[0]
    assert m["Date"] and m["Message-ID"].endswith("@exemplo.pt>")
