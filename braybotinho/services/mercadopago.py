# -*- coding: utf-8 -*-
"""Pix pelo Mercado Pago (api.mercadopago.com), para a página /apoiar.

Só duas chamadas: criar a cobrança Pix (QR Code e copia e cola) e consultar um pagamento.
O token fica só no .env (MP_ACCESS_TOKEN). O aviso que o Mercado Pago manda quando o pagamento muda
não é confiável por si só: quem recebe o aviso sempre consulta o pagamento aqui antes de dar os cookies.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from aiohttp import ClientSession, ClientTimeout

__all__ = ("MercadoPago",)

API = "https://api.mercadopago.com/v1/payments"
EXPIRES_MINUTES = 31  # o Mercado Pago aceita de 30 minutos a 30 dias


class MercadoPago:
    def __init__(self, token: str) -> None:
        self.token = token
        self.session = ClientSession(timeout=ClientTimeout(total=15))

    async def close(self) -> None:
        await self.session.close()

    def headers(self, **extra: str) -> dict:
        return {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json", "Accept": "application/json", **extra}

    async def create_pix(self, *, ref: str, cents: int, description: str, payer_email: str, notification_url: str) -> dict:
        """Cria a cobrança e devolve {"id", "status", "qr_code", "qr_code_base64", "expires"}."""
        expires = datetime.now(timezone(timedelta(hours=-3))) + timedelta(minutes=EXPIRES_MINUTES)
        body = {
            "transaction_amount": cents / 100,
            "description": description,
            "payment_method_id": "pix",
            "external_reference": ref,
            "date_of_expiration": expires.strftime("%Y-%m-%dT%H:%M:%S.000-03:00"),
            "payer": {"email": payer_email},
        }
        if notification_url:
            body["notification_url"] = notification_url
        async with self.session.post(API, json=body, headers=self.headers(**{"X-Idempotency-Key": ref})) as response:
            data = await response.json()
            if response.status not in (200, 201):
                raise LookupError(f"Mercado Pago recusou a cobrança ({response.status}): {data.get('message', '')}")
        pix = (data.get("point_of_interaction") or {}).get("transaction_data") or {}
        if not pix.get("qr_code"):
            raise LookupError("Mercado Pago não devolveu o código Pix")
        return {"id": str(data["id"]), "status": data.get("status", "pending"), "qr_code": pix["qr_code"],
                "qr_code_base64": pix.get("qr_code_base64", ""), "expires": expires.isoformat(timespec="seconds")}

    async def payment(self, payment_id: str) -> dict:
        """{"id", "status", "ref", "cents"} do pagamento, direto do Mercado Pago."""
        async with self.session.get(f"{API}/{payment_id}", headers=self.headers()) as response:
            data = await response.json()
            if response.status != 200:
                raise LookupError(f"Mercado Pago não achou o pagamento {payment_id} ({response.status})")
        return {"id": str(data["id"]), "status": data.get("status", ""), "ref": data.get("external_reference") or "",
                "cents": round(float(data.get("transaction_amount") or 0) * 100)}
