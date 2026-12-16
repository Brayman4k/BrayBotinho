# -*- coding: utf-8 -*-
"""Pix pelo Mercado Pago, pela API de Orders (api.mercadopago.com/v1/orders), para a página /apoiar.

Só duas chamadas: criar o pedido com Pix (QR Code e copia e cola) e consultar um pedido.
O token fica só no .env (MP_ACCESS_TOKEN). O endereço que recebe os avisos fica configurado no painel da
aplicação do Mercado Pago (Webhooks, tópico "Order"), e o aviso não é confiável por si só: quem recebe o aviso
sempre consulta o pedido aqui antes de dar os cookies.

As situações do Mercado Pago viram três: "approved" (pago: processed/accredited), "cancelled" (cancelado,
expirado, falhou, devolvido) e "pending" (o resto, como esperando a transferência).
"""
from __future__ import annotations

from aiohttp import ClientSession, ClientTimeout

__all__ = ("MercadoPago",)

API = "https://api.mercadopago.com/v1/orders"
EXPIRES = "PT31M"  # o Pix vale de 30 minutos a 30 dias; a página espera 31 minutos
CLOSED = ("canceled", "failed", "refunded", "charged_back", "expired")


def amount(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


def to_cents(value) -> int:
    try:
        return round(float(value or 0) * 100)
    except (TypeError, ValueError):
        return 0


class MercadoPago:
    def __init__(self, token: str) -> None:
        self.token = token
        self.session = ClientSession(timeout=ClientTimeout(total=15))

    async def close(self) -> None:
        await self.session.close()

    def headers(self, **extra: str) -> dict:
        return {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json", "Accept": "application/json", **extra}

    async def create_pix(self, *, ref: str, cents: int, description: str, payer_email: str) -> dict:
        """Cria o pedido e devolve {"id", "status", "qr_code", "qr_code_base64"}."""
        body = {
            "type": "online",
            "processing_mode": "automatic",
            "external_reference": ref,
            "description": description,
            "total_amount": amount(cents),
            "payer": {"email": payer_email},
            "transactions": {"payments": [{
                "amount": amount(cents),
                "payment_method": {"id": "pix", "type": "bank_transfer"},
                "expiration_time": EXPIRES,
            }]},
        }
        async with self.session.post(API, json=body, headers=self.headers(**{"X-Idempotency-Key": ref})) as response:
            data = await response.json()
            if response.status not in (200, 201):
                raise LookupError(f"Mercado Pago recusou o pedido ({response.status}): {data.get('message') or data.get('errors') or ''}")
        payments = (data.get("transactions") or {}).get("payments") or [{}]
        pix = payments[0].get("payment_method") or {}
        if not pix.get("qr_code"):
            raise LookupError("Mercado Pago não devolveu o código Pix")
        return {"id": str(data["id"]), "status": data.get("status", ""), "qr_code": pix["qr_code"], "qr_code_base64": pix.get("qr_code_base64", "")}

    async def payment(self, order_id: str) -> dict:
        """{"id", "status", "ref", "cents"} do pedido, direto do Mercado Pago; `cents` é o que foi pago."""
        async with self.session.get(f"{API}/{order_id}", headers=self.headers()) as response:
            data = await response.json()
            if response.status != 200:
                raise LookupError(f"Mercado Pago não achou o pedido {order_id} ({response.status})")
        status, detail = data.get("status", ""), data.get("status_detail", "")
        if status == "processed" and detail == "accredited":
            situation = "approved"
        elif status in CLOSED or detail in CLOSED:
            situation = "cancelled"
        else:
            situation = "pending"
        return {"id": str(data["id"]), "status": situation, "ref": data.get("external_reference") or "",
                "cents": to_cents(data.get("total_paid_amount"))}
