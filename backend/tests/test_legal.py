"""Política de privacidade e termos públicos (D-084)."""
from fastapi.testclient import TestClient

from app.legal import para_html, pagina
from app.main import criar_app


def test_paginas_publicas_sem_sessao(monkeypatch):
    monkeypatch.setenv("WATTWISE_RESPONSAVEL", "Fulano de Tal, NIF 000000000, Rua X, Lisboa")
    monkeypatch.setenv("WATTWISE_EMAIL_PRIVACIDADE", "privacidade@exemplo.pt")
    c = TestClient(criar_app("sqlite:///:memory:"))
    for rota, titulo in (("/privacidade", "Política de Privacidade"), ("/termos", "Termos de Utilização")):
        r = c.get(rota)
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/html"), rota
        assert titulo in r.text and "Fulano de Tal" in r.text and 'href="mailto:privacidade@exemplo.pt"' in r.text
        assert "{{" not in r.text and "Versão provisória" in r.text


def test_sem_email_fica_visivel_que_falta():
    h = pagina("privacidade", {})
    assert "[por preencher]" in h and "{{" not in h


def test_revista_sem_aviso():
    h = pagina("privacidade", {"WATTWISE_LEGAL_REVISTO": "1", "WATTWISE_RESPONSAVEL": "X", "WATTWISE_EMAIL_PRIVACIDADE": "a@b.pt"})
    assert "Versão provisória" not in h


def test_conteudo_cobre_o_que_a_app_faz():
    h = pagina("privacidade", {})
    for tema in ("Dados de saúde", "consentimento explícito", "Intervals.icu", "calendário", "Frankfurt", "CNPD", "10 anos", "14 anos"):
        assert tema in h, tema


def test_markdown_tabelas_listas_e_escape():
    h = para_html("# T\n\n| a | b |\n| --- | --- |\n| **x** | <y> |\n\n- um\n- dois\n\ntexto www.cnpd.pt")
    assert "<h1>T</h1>" in h and "<td><strong>x</strong></td><td>&lt;y&gt;</td>" in h
    assert "<ul><li>um</li><li>dois</li></ul>" in h and 'href="https://www.cnpd.pt"' in h


def test_contactos_com_icones_e_voltar():
    h = pagina("privacidade", {"WATTWISE_EMAIL_PRIVACIDADE": "dados@exemplo.pt"})
    assert 'class="contacto"' in h and 'href="mailto:dados@exemplo.pt"' in h and 'href="https://wattwise-exb4.onrender.com"' in h
    assert 'class="voltar" href="/"' in h and "<h3>" in h and "@email" not in h


def test_o_que_a_politica_promete_existe():
    h = pagina("privacidade", {})
    for tema in ("Stripe", "Exportar os meus dados", "Apagar a conta e todos os dados", "Não enviamos os teus dados a serviços de inteligência"):
        assert tema in h, tema


def test_nome_e_nif_do_responsavel():
    priv, termos = pagina("privacidade", {}), pagina("termos", {})
    assert "O responsável pelos teus dados é Paulo Lopes." in priv and "241693020" not in priv
    assert "Paulo Lopes, NIF 241693020, contacto" in termos
    t2 = pagina("termos", {"WATTWISE_RESPONSAVEL": "Wattwise, Lda.", "WATTWISE_NIF": "500000000", "WATTWISE_MORADA": "Rua X, Porto"})
    assert "Wattwise, Lda., NIF 500000000, Rua X, Porto, contacto" in t2
