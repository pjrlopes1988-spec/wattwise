"""Palavras-passe e sessões (D-078). Só biblioteca padrão: scrypt para as palavras-passe, códigos aleatórios
de 256 bits para as sessões (guardados como resumo SHA-256)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets

N, R, P = 2**14, 8, 1
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def resumir_senha(senha: str) -> str:
    sal = secrets.token_bytes(16)
    h = hashlib.scrypt(senha.encode(), salt=sal, n=N, r=R, p=P, dklen=32)
    return f"scrypt${N}${R}${P}${base64.b64encode(sal).decode()}${base64.b64encode(h).decode()}"


def confirmar_senha(senha: str, guardado: str) -> bool:
    try:
        _, n, r, p, sal, h = guardado.split("$")
        novo = hashlib.scrypt(senha.encode(), salt=base64.b64decode(sal), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(novo, base64.b64decode(h))
    except (ValueError, TypeError):
        return False


def novo_token() -> tuple[str, str]:
    """Devolve (código para o telemóvel, resumo para a base de dados)."""
    t = secrets.token_urlsafe(32)
    return t, resumir_token(t)


def resumir_token(t: str) -> str:
    return hashlib.sha256(t.encode()).hexdigest()


def normalizar_email(email: str) -> str:
    return email.strip().lower()


def email_valido(email: str) -> bool:
    return len(email) <= 254 and bool(EMAIL.match(email))


def enviador_smtp():  # type: ignore[no-untyped-def]
    """Envio por SMTP com STARTTLS, configurado por variáveis de ambiente. Sem configuração devolve None."""
    import os
    host, de = os.environ.get("WATTWISE_SMTP_HOST"), os.environ.get("WATTWISE_EMAIL_DE")
    if not host or not de:
        return None
    porta = int(os.environ.get("WATTWISE_SMTP_PORTA", "587"))
    utilizador, senha = os.environ.get("WATTWISE_SMTP_UTILIZADOR"), os.environ.get("WATTWISE_SMTP_SENHA")

    def enviar(para: str, assunto: str, texto: str) -> None:
        import smtplib
        import ssl
        from email.message import EmailMessage
        m = EmailMessage()
        m["From"], m["To"], m["Subject"] = de, para, assunto
        m.set_content(texto)
        with smtplib.SMTP(host, porta, timeout=20) as srv:
            srv.starttls(context=ssl.create_default_context())
            if utilizador and senha:
                srv.login(utilizador, senha)
            srv.send_message(m)
    return enviar
