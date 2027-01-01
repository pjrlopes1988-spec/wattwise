"""Notificação de manhã por Web Push (D-110). O envio é simulado."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from app.main import criar_app
from conftest import PERFIL, com_conta

SUB = {"endpoint": "https://web.push.apple.com/QGx123", "keys": {"p256dh": "BOr" + "a" * 84, "auth": "k8J" + "b" * 19}}


def _app(agora):
    enviados = []

    def enviar(sub, dados):
        enviados.append((sub["endpoint"], dados))
        return 201
    c = com_conta(TestClient(criar_app("sqlite:///:memory:", relogio=lambda: agora[0].date(), chave_cifra="segredo-teste",
                                       enviar_push=enviar, agora_utc=lambda: agora[0])))
    aid = c.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}).json()["id"]
    return c, aid, enviados


def _lisboa(h, m, d=None):
    d = d or date.today()
    return datetime(d.year, d.month, d.day, h, m, tzinfo=ZoneInfo("Europe/Lisbon")).astimezone(timezone.utc)


def test_ativar_escolher_hora_e_desligar():
    agora = [_lisboa(6, 0)]
    c, aid, _ = _app(agora)
    r = c.get(f"/atletas/{aid}/notificacoes").json()
    assert r["ativa"] is False and r["hora"] == "07:30" and len(r["chave_publica"]) == 87
    assert c.get(f"/atletas/{aid}/notificacoes").json()["chave_publica"] == r["chave_publica"]   # a chave não muda
    assert c.put(f"/atletas/{aid}/notificacoes", json={"subscricao": SUB, "hora": "07:00"}).status_code == 200
    r = c.get(f"/atletas/{aid}/notificacoes").json()
    assert r["ativa"] and r["hora"] == "07:00" and r["dispositivos"] == 1
    assert c.put(f"/atletas/{aid}/notificacoes", json={"hora": "05:13"}).status_code == 422
    assert c.delete(f"/atletas/{aid}/notificacoes", params={"endpoint": SUB["endpoint"]}).status_code == 200
    assert c.get(f"/atletas/{aid}/notificacoes").json()["ativa"] is False


def test_recusa_servicos_desconhecidos():
    c, aid, _ = _app([_lisboa(6, 0)])
    mau = {**SUB, "endpoint": "https://intranet.exemplo/roubar"}
    assert c.put(f"/atletas/{aid}/notificacoes", json={"subscricao": mau}).status_code == 422
    mau = {**SUB, "endpoint": "http://web.push.apple.com/x"}
    assert c.put(f"/atletas/{aid}/notificacoes", json={"subscricao": mau}).status_code == 422


def test_envia_uma_vez_a_hora_certa_e_teste():
    agora = [_lisboa(7, 0)]
    c, aid, enviados = _app(agora)
    c.put(f"/atletas/{aid}/notificacoes", json={"subscricao": SUB, "hora": "07:30"})
    c.app.state.enviar_notificacoes()
    assert enviados == []                                   # ainda não são 7h30
    agora[0] = _lisboa(7, 35)
    c.app.state.enviar_notificacoes()
    c.app.state.enviar_notificacoes()
    plano = c.get(f"/atletas/{aid}/plano").json()
    tem_treino = any(t["data"] == date.today().isoformat() for s in plano["semanas"] for t in s["treinos"])
    assert len(enviados) == (1 if tem_treino else 0)
    if tem_treino:
        assert '"titulo": "Hoje:' in enviados[0][1] or "prova" in enviados[0][1]
    r = c.post(f"/atletas/{aid}/notificacoes/teste")
    assert r.status_code == 200 and r.json()["enviadas"] == 1


def test_subscricao_expirada_e_apagada():
    agora = [_lisboa(6, 0)]

    def enviar(sub, dados):
        return 410
    c = com_conta(TestClient(criar_app("sqlite:///:memory:", chave_cifra="x", enviar_push=enviar,
                                       agora_utc=lambda: agora[0])))
    aid = c.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}).json()["id"]
    c.put(f"/atletas/{aid}/notificacoes", json={"subscricao": SUB})
    assert c.post(f"/atletas/{aid}/notificacoes/teste").json() == {"enviadas": 0, "falhadas": 1}
    assert c.get(f"/atletas/{aid}/notificacoes").json()["ativa"] is False
