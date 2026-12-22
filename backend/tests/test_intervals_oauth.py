"""Cada atleta liga a sua conta do Intervals.icu por OAuth ("Ligar com Intervals", D-080).

Fluxo oficial (forum.intervals.icu/t/2759): /oauth/authorize?client_id&redirect_uri&scope&state (+ PKCE S256) →
volta com ?code&state → POST /api/oauth/token → {"access_token", "athlete": {"id"}}. Nas chamadas usa-se o atleta "0".
"""
import base64
import hashlib
from urllib.parse import parse_qs, urlparse

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from app.db import TokenIntervalsDB
from app.main import criar_app
from conftest import PERFIL
from test_intervals import IntervalsFalso

CHAVE = "segredo do servidor gerado pelo alojamento="


class Oauth:
    """Imita o Intervals.icu: troca de código e um cliente por token."""

    def __init__(self):
        self.fonte = IntervalsFalso()
        self.trocas: list[dict] = []
        self.tokens: list[str] = []
        self.desligados: list[str] = []

    def trocar(self, codigo, verificador, redirect_uri):
        self.trocas.append({"codigo": codigo, "verificador": verificador, "redirect_uri": redirect_uri})
        if codigo == "mau":
            raise RuntimeError("código recusado")
        return {"access_token": "token-secreto-123", "scope": "ACTIVITY:READ,WELLNESS:READ",
                "athlete": {"id": "2049151", "name": "Ana"}}

    def fabrica(self, token):
        self.tokens.append(token)
        oauth = self

        class Cliente(type(self.fonte)):
            def desligar_app(self_):
                oauth.desligados.append(token)
        c = Cliente()
        c.__dict__.update(self.fonte.__dict__)
        return c


def app_oauth(o: Oauth, **kw) -> TestClient:
    return TestClient(criar_app("sqlite:///:memory:", admins=(), inscricao_aberta=True, trocar_codigo_oauth=o.trocar,
                                fabrica_intervals=o.fabrica, intervals_oauth_cliente=kw.pop("cliente", "cliente-wattwise"),
                                chave_cifra=kw.pop("chave", CHAVE), url_site="https://wattwise.exemplo", **kw),
                      follow_redirects=False)


def atleta_com_conta(c: TestClient) -> tuple[dict, int]:
    t = c.post("/contas", json={"email": "ana@exemplo.pt", "senha": "uma-senha-boa-123"}).json()["token"]
    h = {"Authorization": f"Bearer {t}"}
    aid = c.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}, headers=h).json()["id"]
    return h, aid


def ligar(c: TestClient, h: dict, codigo: str = "codigo-bom"):
    url = c.get("/intervals/oauth/inicio", headers=h).json()["url"]
    q = parse_qs(urlparse(url).query)
    return url, q, c.get("/intervals/oauth/retorno", params={"code": codigo, "state": q["state"][0]})


def test_endereco_de_autorizacao_oficial_com_pkce():
    o = Oauth()
    c = app_oauth(o)
    h, _ = atleta_com_conta(c)
    url = c.get("/intervals/oauth/inicio", headers=h).json()["url"]
    u, q = urlparse(url), parse_qs(urlparse(url).query)
    assert (u.scheme, u.netloc, u.path) == ("https", "intervals.icu", "/oauth/authorize")
    assert q["client_id"] == ["cliente-wattwise"]
    assert q["redirect_uri"] == ["https://wattwise.exemplo/intervals/oauth/retorno"]
    assert q["scope"] == ["ACTIVITY:READ,WELLNESS:READ,CALENDAR:WRITE"]
    assert q["code_challenge_method"] == ["S256"] and len(q["state"][0]) >= 32


def test_ligacao_completa_importa_as_voltas():
    o = Oauth()
    c = app_oauth(o)
    h, aid = atleta_com_conta(c)
    _, q, r = ligar(c, h)
    assert r.status_code in (302, 303, 307) and r.headers["location"] == "https://wattwise.exemplo/?intervals=ligado"
    troca = o.trocas[0]
    desafio = base64.urlsafe_b64encode(hashlib.sha256(troca["verificador"].encode()).digest()).rstrip(b"=").decode()
    assert desafio == q["code_challenge"][0]                         # PKCE certo
    assert troca["redirect_uri"] == "https://wattwise.exemplo/intervals/oauth/retorno"
    a = c.get(f"/atletas/{aid}", headers=h).json()
    assert a["intervals"]["atleta_intervals"] == "2049151" and a["intervals"]["modo"] == "atleta"
    assert o.tokens and set(o.tokens) == {"token-secreto-123"}
    assert ("atividades", "0") in {p[:2] for p in o.fonte.pedidos}   # atleta "0" = o dono do token
    assert len(c.get(f"/atletas/{aid}/exportar", headers=h).json()["atividades"]) == 2


def test_token_guardado_cifrado():
    o = Oauth()
    c = app_oauth(o)
    h, aid = atleta_com_conta(c)
    ligar(c, h)
    with c.app.state.sessoes() as s:
        guardado = s.get(TokenIntervalsDB, aid).token_cifrado
    assert "token-secreto-123" not in guardado
    derivada = base64.urlsafe_b64encode(hashlib.sha256(CHAVE.encode()).digest())
    assert Fernet(derivada).decrypt(guardado.encode()).decode() == "token-secreto-123"


def test_estado_invalido_ou_recusa_nao_liga():
    o = Oauth()
    c = app_oauth(o)
    h, aid = atleta_com_conta(c)
    r = c.get("/intervals/oauth/retorno", params={"code": "x", "state": "inventado"})
    assert r.headers["location"] == "https://wattwise.exemplo/?intervals=erro"
    url = c.get("/intervals/oauth/inicio", headers=h).json()["url"]
    estado = parse_qs(urlparse(url).query)["state"][0]
    r = c.get("/intervals/oauth/retorno", params={"error": "access_denied", "state": estado})
    assert r.headers["location"] == "https://wattwise.exemplo/?intervals=recusado"
    _, _, r = ligar(c, h, codigo="mau")
    assert r.headers["location"] == "https://wattwise.exemplo/?intervals=erro"
    assert c.get(f"/atletas/{aid}", headers=h).json()["intervals"] is None
    assert o.trocas and not o.tokens


def test_estado_so_serve_uma_vez():
    o = Oauth()
    c = app_oauth(o)
    h, _ = atleta_com_conta(c)
    _, q, _ = ligar(c, h)
    r = c.get("/intervals/oauth/retorno", params={"code": "codigo-bom", "state": q["state"][0]})
    assert r.headers["location"] == "https://wattwise.exemplo/?intervals=erro"


def test_desligar_e_apagar_conta_revogam_o_token():
    o = Oauth()
    c = app_oauth(o)
    h, aid = atleta_com_conta(c)
    ligar(c, h)
    assert c.delete(f"/atletas/{aid}/intervals", headers=h).status_code == 204
    assert o.desligados == ["token-secreto-123"]
    ligar(c, h)
    assert c.delete("/eu", headers=h).status_code == 204
    assert o.desligados == ["token-secreto-123", "token-secreto-123"]


def test_sem_registo_da_app_nao_ha_ligacao():
    o = Oauth()
    c = app_oauth(o, cliente="")
    h, _ = atleta_com_conta(c)
    assert c.get("/intervals/oauth/inicio", headers=h).status_code == 503
    assert c.get("/eu", headers=h).json()["intervals_oauth"] is False
