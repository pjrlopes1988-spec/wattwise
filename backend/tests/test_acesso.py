"""Ligação à base de dados do alojamento. (A palavra-passe única de D-077 foi substituída pelas contas, D-078.)"""


def test_url_postgres_do_alojamento():
    from app.db import normalizar_url
    assert normalizar_url("postgres://u:p@h:5432/db") == "postgresql+psycopg://u:p@h:5432/db"
    assert normalizar_url("postgresql://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    assert normalizar_url("sqlite:///x.db") == "sqlite:///x.db"
