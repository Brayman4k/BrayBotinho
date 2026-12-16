# -*- coding: utf-8 -*-
"""Página /apoiar: Pix pelo Mercado Pago (simulado) que vira 10 cookies por real, uma vez só."""
import time

import pytest
from aiohttp.test_utils import TestClient, TestServer

from braybotinho import config
from braybotinho.models import pix_payment, support
from braybotinho.models.user import UserModel
from braybotinho.web.painel import SESSION_COOKIE, Painel, sign

SITE = "https://site.test"
MP = "api.mercadopago.com/v1/orders"


@pytest.fixture
async def apoio(bot, monkeypatch):
    monkeypatch.setattr(config, "mp_access_token", "TEST-token")
    p = Painel(bot, secret="segredo", site_url=SITE, port=0)
    client = TestClient(TestServer(p.app))
    await client.start_server()
    client.painel = p
    yield client
    await p.stop()
    await client.close()


def logged(client, user_id="7001", login="apoiadora"):
    client.session.cookie_jar.update_cookies({SESSION_COOKIE: sign({"id": user_id, "login": login, "exp": int(time.time()) + 60}, "segredo")})


def created(mp_id="ORD111"):
    return {"id": mp_id, "status": "action_required", "status_detail": "waiting_transfer", "transactions": {"payments": [
        {"id": "PAY1", "payment_method": {"id": "pix", "type": "bank_transfer", "qr_code": "00020126pix", "qr_code_base64": "aW1n"}}]}}


def payment(ref, *, mp_id="ORD111", status="processed", detail="accredited", paid="5.00"):
    return {"id": mp_id, "status": status, "status_detail": detail, "external_reference": ref, "total_amount": "5.00",
            "total_paid_amount": paid if status == "processed" else "0.00"}


async def ask_pix(client, valor="5,00"):
    return await client.post("/painel/api/apoio/pix", json={"valor": valor}, headers={"Origin": SITE})


async def test_page_info_and_login_required(apoio):
    info = await (await apoio.get("/painel/api/apoio")).json()
    assert info["ativo"] and not info["logado"] and info["cookies_por_real"] == 10
    assert (await ask_pix(apoio)).status == 401


async def test_login_for_apoio_asks_no_permissions(apoio):
    r = await apoio.get("/painel/entrar?para=apoio", allow_redirects=False)
    location = r.headers["Location"]
    assert "scope=&" in location and "-apoio" in location


async def test_pix_flow_credits_cookies_once(apoio, http):
    logged(apoio)
    http.add(MP, created())
    r = await ask_pix(apoio)
    data = await r.json()
    assert r.status == 200 and data["valor"] == "R$ 5,00" and data["cookies"] == 50 and data["copia_e_cola"] == "00020126pix"
    sent = http.calls[-1]
    assert sent.json["total_amount"] == "5.00" and sent.json["type"] == "online"
    pix = sent.json["transactions"]["payments"][0]
    assert pix["amount"] == "5.00" and pix["payment_method"] == {"id": "pix", "type": "bank_transfer"} and pix["expiration_time"] == "PT31M"
    assert sent.json["external_reference"] == data["ref"] and sent.headers["X-Idempotency-Key"] == data["ref"]
    ref = data["ref"]

    # ainda não pagou
    http.add(f"{MP}/ORD111", payment(ref, status="action_required", detail="waiting_transfer"))
    assert (await (await apoio.get(f"/painel/api/apoio/pix/{ref}")).json())["situacao"] == "pendente"

    # o aviso do Mercado Pago chega: o bot confere lá e dá os cookies
    http.add(f"{MP}/ORD111", payment(ref))
    before = support.total("apoiadora")
    r = await apoio.post("/painel/api/apoio/aviso", json={"type": "order", "data": {"id": "ORD111"}})
    assert r.status == 200
    assert UserModel.get("7001").cookies.stocked == 50
    assert support.total("apoiadora") == before + 500

    # aviso repetido e a página conferindo de novo: nada em dobro
    await apoio.post("/painel/api/apoio/aviso", json={"type": "order", "data": {"id": "ORD111"}})
    apoio.painel._pix_checked.clear()
    assert (await (await apoio.get(f"/painel/api/apoio/pix/{ref}")).json()) == {"situacao": "pago", "cookies": 50}
    assert UserModel.get("7001").cookies.stocked == 50


async def test_payment_that_does_not_match_gives_nothing(apoio, http):
    logged(apoio, user_id="7002", login="espertinho")
    http.add(MP, created("ORD222"))
    ref = (await (await ask_pix(apoio, "50")).json())["ref"]
    http.add(f"{MP}/ORD222", payment(ref, mp_id="ORD222", paid="1.00"))  # pagou R$ 1 num pedido de R$ 50
    await apoio.post("/painel/api/apoio/aviso", json={"type": "order", "data": {"id": "ORD222"}})
    assert pix_payment.get(ref)["credited_on"] is None
    assert UserModel.get_or_none("7002") is None or not UserModel.get("7002").cookies


async def test_only_the_owner_sees_the_charge(apoio, http):
    logged(apoio, user_id="7003", login="dona")
    http.add(MP, created("ORD333"))
    ref = (await (await ask_pix(apoio)).json())["ref"]
    logged(apoio, user_id="7004", login="curioso")
    assert (await apoio.get(f"/painel/api/apoio/pix/{ref}")).status == 404


@pytest.mark.parametrize("valor", ["0,50", "501", "abc", ""])
async def test_value_limits(apoio, valor):
    logged(apoio, user_id="7005", login="limites")
    r = await ask_pix(apoio, valor)
    assert r.status == 400 and "R$ 1,00 a R$ 500,00" in (await r.json())["erro"]


async def test_too_many_charges_per_hour(apoio, http):
    logged(apoio, user_id="7006", login="apressado")
    http.add(MP, created("ORD444"))
    for _ in range(pix_payment.MAX_OPEN_PER_HOUR):
        assert (await ask_pix(apoio, "1")).status == 200
    assert (await ask_pix(apoio, "1")).status == 429


async def test_mercadopago_failure_leaves_nothing_behind(apoio, http):
    logged(apoio, user_id="7007", login="azarado")
    http.add(MP, {"message": "erro"}, status=500)
    assert (await ask_pix(apoio)).status == 502
    assert pix_payment.recent_count("7007", "2000-01-01") == 0


async def test_page_off_without_token(apoio, monkeypatch):
    monkeypatch.setattr(config, "mp_access_token", "")
    logged(apoio, user_id="7008", login="cedo")
    assert (await (await apoio.get("/painel/api/apoio")).json())["ativo"] is False
    assert (await ask_pix(apoio)).status == 503


async def test_fake_webhook_without_payment_is_ignored(apoio, http):
    http.add(f"{MP}/ORD999", payment("outra-coisa", mp_id="ORD999"))
    assert (await apoio.post("/painel/api/apoio/aviso", json={"type": "order", "data": {"id": "ORD999"}})).status == 200
    assert (await apoio.post("/painel/api/apoio/aviso", json={"type": "order", "data": {"id": "../x"}})).status == 200
    assert (await apoio.post("/painel/api/apoio/aviso", data="lixo")).status == 200


async def test_expired_order_is_cancelled(apoio, http):
    logged(apoio, user_id="7009", login="atrasado")
    http.add(MP, created("ORD555"))
    ref = (await (await ask_pix(apoio)).json())["ref"]
    http.add(f"{MP}/ORD555", payment(ref, mp_id="ORD555", status="canceled", detail="expired"))
    apoio.painel._pix_checked.clear()
    assert (await (await apoio.get(f"/painel/api/apoio/pix/{ref}")).json())["situacao"] == "cancelado"
    assert pix_payment.get(ref)["status"] == "cancelled"
