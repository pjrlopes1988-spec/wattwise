"""Os meus dados: peso, FC, equipamento, nível… editáveis no Perfil; peso também do Intervals (D-096)."""
from fastapi.testclient import TestClient

from app.main import criar_app
from conftest import PERFIL, com_conta
from test_intervals import IntervalsFalso, _app_fixa, _bem


def _cli():
    c = com_conta(TestClient(criar_app("sqlite:///:memory:")))
    return c, c.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}).json()["id"]


def test_atleta_muda_os_seus_dados():
    c, aid = _cli()
    corpo = {"peso_kg": 68.4, "fc_max": 186, "fc_repouso": 48, "fc_limiar": 168, "nivel": "avancado",
             "disciplina": "gravel", "sexo": "M", "data_nascimento": "1988-03-02",
             "equipamento": {"potenciometro": True, "rolo_inteligente": True, "cinta_fc": False}}
    r = c.put(f"/atletas/{aid}/dados", json=corpo)
    assert r.status_code == 200, r.text
    p = c.get(f"/atletas/{aid}").json()["perfil"]
    assert (p["peso_kg"], p["nivel"], p["disciplina"], p["data_nascimento"]) == (68.4, "avancado", "gravel", "1988-03-02")
    assert p["fc_max"] == {"valor": 186.0, "fonte": "atleta"} and p["fc_repouso"]["valor"] == 48 and p["fc_limiar"]["valor"] == 168
    assert p["equipamento"] == {"potenciometro": True, "rolo_inteligente": True, "cinta_fc": False}


def test_so_muda_o_que_vem_no_pedido():
    c, aid = _cli()
    antes = c.get(f"/atletas/{aid}").json()["perfil"]
    assert c.put(f"/atletas/{aid}/dados", json={"peso_kg": 71}).status_code == 200
    depois = c.get(f"/atletas/{aid}").json()["perfil"]
    assert depois["peso_kg"] == 71 and depois["nivel"] == antes["nivel"] and depois["fc_max"] == antes["fc_max"]


def test_valores_impossiveis_sao_recusados():
    c, aid = _cli()
    for corpo in ({"peso_kg": 12}, {"fc_max": 300}, {"fc_repouso": 15}, {"fc_limiar": 190, "fc_max": 180},
                  {"nivel": "profissional"}, {"disciplina": "pista"}):
        assert c.put(f"/atletas/{aid}/dados", json=corpo).status_code == 422, corpo


def test_peso_vem_do_intervals_sem_apagar_o_que_o_atleta_escreveu_depois():
    falso = IntervalsFalso()
    falso.dias_bem_estar = [_bem("2026-12-03", hrv=60, weight=70.2), _bem("2026-12-04", hrv=61, weight=69.8),
                            _bem("2026-12-05", hrv=62, weight=99.0, tempWeight=True)]   # peso provisório: ignora
    c, aid = _app_fixa(falso, "2026-12-05")
    c.post(f"/atletas/{aid}/intervals/sincronizar")
    assert c.get(f"/atletas/{aid}").json()["perfil"]["peso_kg"] == 69.8      # o mais recente
    c.put(f"/atletas/{aid}/dados", json={"peso_kg": 68.0})                   # o atleta corrige hoje
    c.post(f"/atletas/{aid}/intervals/sincronizar", params={"dias": 5})
    assert c.get(f"/atletas/{aid}").json()["perfil"]["peso_kg"] == 68.0      # pesagem antiga não sobrepõe
