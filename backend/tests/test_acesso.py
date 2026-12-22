"""Palavra-passe de acesso provisória (D-077), até haver contas de atleta."""
import base64

from fastapi.testclient import TestClient

from app.main import criar_app


def _auth(senha):
    return {"Authorization": "Basic " + base64.b64encode(f"paulo:{senha}".encode()).decode()}


def test_sem_senha_definida_fica_aberto():
    c = TestClient(criar_app("sqlite:///:memory:", senha_acesso=""))
    assert c.get("/treinador/atletas").status_code != 401


def test_com_senha_pede_credenciais():
    c = TestClient(criar_app("sqlite:///:memory:", senha_acesso="certa"))
    assert c.get("/saude").status_code == 200                       # verificação do servidor fica aberta
    r = c.get("/atletas/1")
    assert r.status_code == 401 and "Basic" in r.headers["www-authenticate"]
    assert c.get("/atletas/1", headers=_auth("errada")).status_code == 401
    assert c.get("/atletas/1", headers=_auth("certa")).status_code == 404   # passou a proteção (atleta não existe)


def test_url_postgres_do_alojamento():
    from app.db import normalizar_url
    assert normalizar_url("postgres://u:p@h:5432/db") == "postgresql+psycopg://u:p@h:5432/db"
    assert normalizar_url("postgresql://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    assert normalizar_url("sqlite:///x.db") == "sqlite:///x.db"
