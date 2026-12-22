"""Galeria de treinos e mudar o treino do dia (D-081)."""
from conftest import PERFIL


def test_galeria_lista_e_filtra(cliente):
    todos = cliente.get("/treinos").json()
    assert len(todos) >= 200
    t = todos[0]
    assert {"id", "nome", "tipo", "ambiente", "minutos", "carga", "dificuldade", "passos"} <= set(t)
    assert 1 <= t["dificuldade"] <= 5
    vo2 = cliente.get("/treinos", params={"tipo": "vo2max", "ambiente": "indoor", "minutos_max": 60}).json()
    assert vo2 and all(x["tipo"] == "vo2max" and x["ambiente"] == "indoor" and x["minutos"] <= 60 for x in vo2)


def test_galeria_precisa_de_sessao(cliente):
    from fastapi.testclient import TestClient
    sem = TestClient(cliente.app)
    assert sem.get("/treinos").status_code == 401


def test_detalhe_com_alvos_do_atleta(cliente, atleta):
    tid = cliente.get("/treinos", params={"tipo": "limiar", "ambiente": "indoor"}).json()[0]["id"]
    d = cliente.get(f"/atletas/{atleta}/treinos/{tid}").json()
    assert d["id"] == tid and any("W" in p["alvo"] for p in d["passos"])   # FTP 250: alvos em watts
    assert cliente.get(f"/atletas/{atleta}/treinos/nao-existe").status_code == 404


def test_trocar_o_treino_de_hoje(cliente, atleta):
    antes = cliente.get(f"/atletas/{atleta}/hoje").json()
    proposto = antes["treino"]["opcoes"][0]["id"] if antes["treino"] else None
    novo = next(x for x in cliente.get("/treinos", params={"tipo": "sweetspot", "ambiente": "indoor"}).json() if x["id"] != proposto)
    r = cliente.post(f"/atletas/{atleta}/hoje/trocar", json={"treino_id": novo["id"]})
    assert r.status_code == 200, r.text
    h = cliente.get(f"/atletas/{atleta}/hoje").json()
    assert h["trocado"] is True and [o["id"] for o in h["treino"]["opcoes"]] == [novo["id"]]
    assert h["treino"]["papel"] == "escolha_atleta"
    assert (h["treino_proposto"]["opcoes"][0]["id"] if h["treino_proposto"] else None) == proposto
    # voltar ao proposto
    assert cliente.delete(f"/atletas/{atleta}/hoje/trocar").status_code == 204
    h = cliente.get(f"/atletas/{atleta}/hoje").json()
    assert h["trocado"] is False


def test_dia_de_recuperar_so_deixa_treinos_leves(cliente, atleta):
    # questionário com dor forte e muito cansaço → dia vermelho
    cliente.post(f"/atletas/{atleta}/manha", json={"cansaco": 5, "dores": 5, "stress": 5, "humor": 1, "sono_h": 4})
    h = cliente.get(f"/atletas/{atleta}/hoje").json()
    assert h["estado"] in ("vermelho", "bloqueado"), h["estado"]
    duro = cliente.get("/treinos", params={"tipo": "vo2max"}).json()[0]["id"]
    r = cliente.post(f"/atletas/{atleta}/hoje/trocar", json={"treino_id": duro})
    assert r.status_code == 409
    if h["estado"] == "vermelho":
        leve = cliente.get("/treinos", params={"tipo": "recuperacao"}).json()[0]["id"]
        assert cliente.post(f"/atletas/{atleta}/hoje/trocar", json={"treino_id": leve}).status_code == 200


def test_troca_so_para_hoje_ou_dias_seguintes(cliente, atleta):
    from datetime import date, timedelta
    tid = cliente.get("/treinos").json()[0]["id"]
    ontem = (date.today() - timedelta(days=1)).isoformat()
    assert cliente.post(f"/atletas/{atleta}/hoje/trocar", json={"treino_id": tid, "data": ontem}).status_code == 422
    assert cliente.post(f"/atletas/{atleta}/hoje/trocar", json={"treino_id": "nao-existe"}).status_code == 404


def test_exportar_envia_o_treino_trocado(cliente, atleta):
    from datetime import date
    novo = cliente.get("/treinos", params={"tipo": "limiar", "ambiente": "indoor"}).json()[0]
    cliente.post(f"/atletas/{atleta}/hoje/trocar", json={"treino_id": novo["id"]})
    r = cliente.get(f"/atletas/{atleta}/treinos/{date.today().isoformat()}/exportar", params={"formato": "zwo", "ambiente": "indoor"})
    assert r.status_code == 200 and novo["nome"] in r.text


def test_guia_do_treino(cliente, atleta):
    g = cliente.get("/treinos").json()[0]["guia"]
    assert g["objetivo"] and g["ajuda"] and g["como"] and g["sensacao"]
    tid = cliente.get("/treinos", params={"tipo": "limiar", "ambiente": "indoor"}).json()[0]["id"]
    d = cliente.get(f"/atletas/{atleta}/treinos/{tid}").json()
    assert any(" W" in l for l in d["guia"]["como"])           # com o FTP do atleta: em watts
    h = cliente.get(f"/atletas/{atleta}/hoje").json()
    if h["treino"]:
        assert "guia" in h["treino"]["opcoes"][0]
