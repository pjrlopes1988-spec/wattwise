"""Subscrição paga com o Stripe (D-085). Só chamadas verificadas na especificação oficial
(github.com/stripe/openapi, spec3.json 2026-09-30) e na biblioteca oficial stripe-python (assinatura dos webhooks).

- Checkout: POST /v1/checkout/sessions (mode=subscription, line_items, success_url, cancel_url, client_reference_id,
  customer_email, locale, subscription_data[trial_end|metadata]) → {"url"}
- Portal do cliente: POST /v1/billing_portal/sessions (customer, return_url, locale) → {"url"}
- Preço: GET /v1/prices/{id} → unit_amount (cêntimos), currency, recurring.interval
- Cancelar: DELETE /v1/subscriptions/{id}
- Webhook: cabeçalho Stripe-Signature "t=…,v1=…"; v1 = HMAC-SHA256(segredo, f"{t}.{corpo}"); tolerância 300 s.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any

import httpx

BASE = "https://api.stripe.com"


class ErroStripe(Exception):
    pass


def formulario(dados: dict[str, Any], prefixo: str = "") -> list[tuple[str, str]]:
    """Codifica dicionários/listas como o Stripe espera: a[b][0][c]=valor."""
    out: list[tuple[str, str]] = []
    for k, v in dados.items():
        chave = f"{prefixo}[{k}]" if prefixo else str(k)
        if v is None:
            continue
        if isinstance(v, dict):
            out += formulario(v, chave)
        elif isinstance(v, list):
            for i, x in enumerate(v):
                out += formulario(x, f"{chave}[{i}]") if isinstance(x, dict) else [(f"{chave}[{i}]", str(x))]
        elif isinstance(v, bool):
            out.append((chave, "true" if v else "false"))
        else:
            out.append((chave, str(v)))
    return out


class ClienteStripe:
    def __init__(self, chave: str, base: str = BASE, tempo_max_s: float = 30.0):
        self._http = httpx.Client(base_url=base, timeout=tempo_max_s, headers={"Authorization": f"Bearer {chave}"})

    def _pedir(self, metodo: str, caminho: str, dados: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            r = self._http.request(metodo, caminho, data=formulario(dados) if dados else None)
        except httpx.HTTPError as e:
            raise ErroStripe(f"sem ligação ao Stripe ({type(e).__name__})") from e
        if r.status_code >= 400:
            try:
                msg = r.json().get("error", {}).get("message", "")
            except ValueError:
                msg = ""
            raise ErroStripe(f"Stripe respondeu {r.status_code}: {msg}"[:300])
        return r.json()

    def criar_checkout(self, *, preco: str, conta_id: int, email: str, sucesso: str, cancelado: str,
                       fim_experiencia: int | None) -> dict[str, Any]:
        return self._pedir("POST", "/v1/checkout/sessions", {
            "mode": "subscription", "line_items": [{"price": preco, "quantity": 1}],
            "success_url": sucesso, "cancel_url": cancelado, "client_reference_id": str(conta_id),
            "customer_email": email, "locale": "pt", "allow_promotion_codes": True,
            "subscription_data": {"trial_end": fim_experiencia, "metadata": {"conta_id": str(conta_id)}},
        })

    def criar_portal(self, cliente: str, voltar: str) -> dict[str, Any]:
        return self._pedir("POST", "/v1/billing_portal/sessions", {"customer": cliente, "return_url": voltar, "locale": "pt"})

    def preco(self, pid: str) -> dict[str, Any]:
        return self._pedir("GET", f"/v1/prices/{pid}")

    def cancelar(self, subscricao: str) -> None:
        self._pedir("DELETE", f"/v1/subscriptions/{subscricao}")


def verificar_assinatura(corpo: bytes, cabecalho: str | None, segredo: str, tolerancia_s: int,
                         agora: float | None = None) -> None:
    """Como a biblioteca oficial (WebhookSignature.verify_header). Levanta ErroStripe se não for do Stripe."""
    if not cabecalho or not segredo:
        raise ErroStripe("assinatura em falta")
    try:
        partes = [p.split("=", 1) for p in cabecalho.split(",")]
        t = int(next(v for k, v in partes if k == "t"))
        assinaturas = [v for k, v in partes if k == "v1"]
    except (StopIteration, ValueError) as e:
        raise ErroStripe("cabeçalho de assinatura inválido") from e
    esperado = hmac.new(segredo.encode(), f"{t}.".encode() + corpo, hashlib.sha256).hexdigest()
    if not any(hmac.compare_digest(esperado, a) for a in assinaturas):
        raise ErroStripe("assinatura não confere")
    if abs((agora or time.time()) - t) > tolerancia_s:
        raise ErroStripe("assinatura fora do prazo")
