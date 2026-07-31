import logging
from pathlib import Path

from aiohttp import web
from aiogram import Bot

from config.settings import get_settings
from db.database import async_session
from db.repository import Repository
from services.order_processor import OrderProcessor
from services.platega import PlategaService
from services.steam import SteamService

logger = logging.getLogger(__name__)


async def platega_callback(request: web.Request) -> web.Response:
    bot: Bot = request.app["bot"]
    settings = get_settings()
    platega = PlategaService(settings.platega_merchant_id, settings.platega_secret)
    steam = SteamService(settings.steam_api_url, settings.steam_api_key)

    merchant_id = request.headers.get("X-MerchantId", "")
    secret = request.headers.get("X-Secret", "")
    if not platega.verify_callback_headers(merchant_id, secret):
        logger.warning("Invalid Platega callback headers")
        return web.Response(status=401, text="Unauthorized")

    try:
        data = await request.json()
    except Exception:
        return web.Response(status=400, text="Invalid JSON")

    transaction_id = data.get("id") or data.get("transactionId")
    status = data.get("status", "")
    payload = data.get("payload", "")

    if not transaction_id:
        return web.Response(status=400, text="Missing transaction id")

    async with async_session() as session:
        repo = Repository(session)
        processor = OrderProcessor(repo, steam, platega, bot)

        order = await repo.get_order_by_payment_id(transaction_id)
        if not order and payload.isdigit():
            order = await repo.get_order(int(payload))

        if not order:
            logger.warning("Order not found for callback tx=%s payload=%s", transaction_id, payload)
            return web.Response(status=404, text="Order not found")

        await repo.log_operation("platega_callback", f"status={status}", order.id)

        if status == PlategaService.CONFIRMED:
            await processor.handle_payment_confirmed(order.id, transaction_id)
        elif status in (PlategaService.CANCELED, PlategaService.FAILED, PlategaService.CHARGEBACKED):
            await processor.handle_payment_cancelled(order.id, status)
        elif status == PlategaService.EXPIRED:
            await processor.handle_payment_expired(order.id)

        await session.commit()

    return web.Response(status=200, text="OK")


async def healthcheck(_request: web.Request) -> web.Response:
    return web.Response(text="OK")


def create_web_app(bot: Bot) -> web.Application:
    settings = get_settings()
    app = web.Application()
    app["bot"] = bot
    app.router.add_post(settings.webhook_path, platega_callback)
    app.router.add_get("/health", healthcheck)
    return app
