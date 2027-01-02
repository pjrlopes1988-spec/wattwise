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
    """Envio por SMTP (STARTTLS na 587, SMTPS na 465), configurado por variáveis de ambiente. Sem configuração devolve None."""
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
        # Data e identificador com o domínio do remetente: sem eles os filtros de lixo (ex.: Outlook) penalizam o email
        from email.utils import formatdate, make_msgid, parseaddr
        m["Date"] = formatdate(localtime=False)
        m["Message-ID"] = make_msgid(domain=parseaddr(de)[1].rpartition("@")[2] or None)
        m.set_content(texto)
        contexto = ssl.create_default_context()
        # Porta 465: ligação cifrada desde o início (SMTPS). Outras portas (587): STARTTLS.
        ligacao = (smtplib.SMTP_SSL(host, porta, timeout=20, context=contexto) if porta == 465
                   else smtplib.SMTP(host, porta, timeout=20))
        with ligacao as srv:
            if porta != 465:
                srv.starttls(context=contexto)
            if utilizador and senha:
                srv.login(utilizador, senha)
            srv.send_message(m)
    return enviar


def explicar_falha_email(erro: Exception) -> str:
    """Diz em português o que costuma estar mal na configuração SMTP (sem mostrar valores secretos)."""
    import smtplib
    import socket
    if isinstance(erro, smtplib.SMTPAuthenticationError):
        return "O servidor de email recusou o login: confirma WATTWISE_SMTP_UTILIZADOR e WATTWISE_SMTP_SENHA no Render."
    if isinstance(erro, smtplib.SMTPSenderRefused):
        return ("O remetente foi recusado: o endereço de WATTWISE_EMAIL_DE tem de ser de um domínio verificado "
                "no fornecedor de email.")
    if isinstance(erro, smtplib.SMTPRecipientsRefused):
        return "O destinatário foi recusado pelo fornecedor de email (conta em modo de teste ou endereço inválido)."
    if isinstance(erro, (socket.timeout, TimeoutError, ConnectionError, socket.gaierror, smtplib.SMTPConnectError,
                         smtplib.SMTPServerDisconnected)):
        return ("Não foi possível falar com o servidor de email: confirma WATTWISE_SMTP_HOST e WATTWISE_SMTP_PORTA "
                "(587 com STARTTLS ou 465 cifrada).")
    return "Falha inesperada a enviar: vê o erro abaixo e a configuração SMTP no Render."
