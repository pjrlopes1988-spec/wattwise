"""A app (o treinador) põe os treinos no calendário do Intervals.icu de cada atleta (D-083).

API oficial (openapi do Intervals.icu): POST /api/v1/athlete/{id}/events/bulk?upsert=true com EventEx
(category WORKOUT/RACE_A..C, start_date_local, type, name, external_id, file_contents + filename .zwo);
PUT /api/v1/athlete/{id}/events/bulk-delete com [{"external_id"}] (só eventos criados pela mesma app OAuth).
Âmbito OAuth: CALENDAR:WRITE.
"""
from datetime import date, timedelta
from urllib.parse import parse_qs, urlparse

from test_intervals_oauth import Oauth, app_oauth, atleta_com_conta, ligar


class OauthCal(Oauth):
    ambitos = "ACTIVITY:READ,WELLNESS:READ,CALENDAR:WRITE"

    def trocar(self, codigo, verificador, redirect_uri):
        r = super().trocar(codigo, verificador, redirect_uri)
        return {**r, "scope": self.ambitos}


def _ligado(o=None):
    o = o or OauthCal()
    c = app_oauth(o)
    h, aid = atleta_com_conta(c)
    ligar(c, h)
    return o, c, h, aid


def test_pede_autorizacao_para_escrever_no_calendario():
    o = OauthCal()
    c = app_oauth(o)
    h, _ = atleta_com_conta(c)
    url = c.get("/intervals/oauth/inicio", headers=h).json()["url"]
    assert "CALENDAR:WRITE" in parse_qs(urlparse(url).query)["scope"][0].split(",")


def test_ao_ligar_os_proximos_dias_vao_para_o_calendario():
    o, c, h, aid = _ligado()
    cal = o.fonte.calendario
    hoje = date.today()
    assert cal, "nada enviado"
    datas = sorted(e["start_date_local"][:10] for e in cal.values())
    assert datas[0] >= hoje.isoformat() and datas[-1] < (hoje + timedelta(days=7)).isoformat()
    e = next(iter(cal.values()))
    assert e["external_id"].startswith("wattwise-") and e["category"] == "WORKOUT"
    assert e["type"] in ("Ride", "VirtualRide") and e["filename"].endswith(".zwo") and "<workout_file>" in e["file_contents"]
    assert "NO QUE TE VAI AJUDAR" in e["file_contents"]                # o guia vai na descrição do treino
    estado = c.get(f"/atletas/{aid}", headers=h).json()["intervals"]
    assert estado["envia_treinos"] is True and estado["ultimo_envio"]


def test_troca_do_treino_de_hoje_atualiza_o_calendario():
    o, c, h, aid = _ligado()
    novo = c.get("/treinos", params={"tipo": "limiar", "ambiente": "indoor"}, headers=h).json()[0]
    c.post(f"/atletas/{aid}/hoje/trocar", json={"treino_id": novo["id"]}, headers=h)
    e = o.fonte.calendario[f"wattwise-{date.today().isoformat()}"]
    assert novo["nome"] in e["name"] and e["type"] == "VirtualRide"


def test_dias_de_descanso_apagam_o_treino_antigo():
    o, c, h, aid = _ligado()
    hoje = date.today()
    descanso = [hoje + timedelta(days=k) for k in range(7)
                if f"wattwise-{(hoje + timedelta(days=k)).isoformat()}" not in o.fonte.calendario]
    assert ("apagar", 0) not in o.fonte.pedidos or not descanso
    if descanso:
        assert any(p[0] == "apagar" for p in o.fonte.pedidos)


def test_sem_autorizacao_de_calendario_nao_escreve():
    o = OauthCal()
    o.ambitos = "ACTIVITY:READ,WELLNESS:READ"              # ligações antigas
    o, c, h, aid = _ligado(o)
    assert not getattr(o.fonte, "calendario", {})
    assert c.get(f"/atletas/{aid}", headers=h).json()["intervals"]["envia_treinos"] is False


def test_desligar_retira_os_treinos_futuros():
    o, c, h, aid = _ligado()
    assert o.fonte.calendario
    c.delete(f"/atletas/{aid}/intervals", headers=h)
    assert not o.fonte.calendario


def test_falha_no_envio_nao_estraga_a_troca():
    o, c, h, aid = _ligado()

    o.fonte.falhar_envio = True
    novo = c.get("/treinos", params={"tipo": "tempo"}, headers=h).json()[0]
    assert c.post(f"/atletas/{aid}/hoje/trocar", json={"treino_id": novo["id"]}, headers=h).status_code == 200
    assert c.get(f"/atletas/{aid}", headers=h).json()["intervals"]["erro_envio"]
