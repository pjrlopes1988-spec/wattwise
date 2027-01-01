"""Prontidão automática (D-112): sensações do Intervals, resposta do atleta prevalece, cartão de prontidão."""
from datetime import date

from app.intervals import medicoes_do_dia
from ww.config import carregar

CFG = carregar()
MAPAS = (CFG.motor.intervals_pior_mais_alto, CFG.motor.intervals_humor)


def test_sensacoes_do_intervals_na_escala_da_wattwise():
    m = medicoes_do_dia({"fatigue": 3, "soreness": 1, "stress": 4, "mood": 4, "sleepQuality": 2, "motivation": 1}, MAPAS)
    assert m == {"cansaco": 4, "dores": 1, "stress": 5, "humor": 1, "sono_qualidade": 2}
    assert medicoes_do_dia({"fatigue": 7, "mood": 0}, MAPAS) == {}                  # fora da escala: ignora
    assert "cansaco" not in medicoes_do_dia({"fatigue": 3})                         # sem mapas: só medições


def test_hoje_usa_as_sensacoes_do_intervals_e_mostra_a_prontidao(cliente, atleta, monkeypatch):
    app = cliente.app
    d = date.today()
    with app.state.sessoes() as s:
        from app.db import BemEstarDB
        s.add(BemEstarDB(atleta_id=atleta, data=d, dados={"sono_h": 7.5, "cansaco": 5, "dores": 4, "stress": 1, "humor": 4,
                                                          "origem": {"sono_h": "intervals", "cansaco": "intervals",
                                                                     "dores": "intervals", "stress": "intervals",
                                                                     "humor": "intervals"}}))
        s.commit()
    h = cliente.get(f"/atletas/{atleta}/hoje").json()
    assert "questionario" not in h["dados_em_falta"]
    assert {x["codigo"] for x in h["sinais"]} >= {"cansaco", "dores"}
    p = h["prontidao"]
    assert p["sono"]["horas"] == 7.5 and p["sensacoes"]["fonte"] == "intervals" and p["sensacoes"]["cansaco"] == 5


def test_resposta_do_atleta_nao_e_apagada_pela_sincronizacao(cliente, atleta):
    d = date.today()
    with cliente.app.state.sessoes() as s:
        from app.db import BemEstarDB
        s.add(BemEstarDB(atleta_id=atleta, data=d, dados={"cansaco": 5, "origem": {"cansaco": "intervals"}}))
        s.commit()
    corpo = {"data": d.isoformat(), "cansaco": 2, "dores": 2, "stress": 2, "humor": 4}
    assert cliente.post(f"/atletas/{atleta}/manha", json=corpo).status_code == 201
    with cliente.app.state.sessoes() as s:
        from sqlalchemy import select
        from app.db import BemEstarDB
        b = s.scalars(select(BemEstarDB).where(BemEstarDB.atleta_id == atleta, BemEstarDB.data == d)).first()
        assert b.dados["cansaco"] == 2 and "cansaco" not in b.dados.get("origem", {})
