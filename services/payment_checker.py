import asyncio
import logging

from aiogram import Bot

from db.models import OrderStatus
from db.database import async_session
from db.repository import Repository
from services.order_processor import OrderProcessor
from services.platega import PlategaService
from services.steam import SteamService
from config.settings import get_settings

logger = logging.getLogger(__name__)


class PaymentChecker:
    """Background poller for pending payments (fallback when webhook is unavailable)."""

    def __init__(self, bot: Bot) -> None:
        self.bot = bot
        self.settings = get_settings()
        self.platega = PlategaService(
            self.settings.platega_merchant_id,
            self.settings.platega_secret,
        )
        self.steam = SteamService(self.settings.steam_api_url, self.settings.steam_api_key)
        self._running = False

    async def start(self) -> None:
        self._running = True
        logger.info("Payment checker started (interval=%ss)", self.settings.payment_poll_interval)
        while self._running:
            try:
                await self._check_pending()
                await self._process_paid()
            except Exception:
                logger.exception("Payment checker iteration failed")
            await asyncio.sleep(self.settings.payment_poll_interval)

    def stop(self) -> None:
        self._running = False

    async def _check_pending(self) -> None:
        async with async_session() as session:
            repo = Repository(session)
            processor = OrderProcessor(repo, self.steam, self.platega, self.bot)
            orders = await repo.get_pending_payment_orders()
            for order in orders:
                if not order.payment_id:
                    continue
                try:
                    status = await self.platega.get_transaction_status(order.payment_id)
                except Exception as exc:
                    logger.warning("Failed to check payment %s: %s", order.payment_id, exc)
                    continue

                if status == PlategaService.CONFIRMED:
                    await processor.handle_payment_confirmed(order.id, order.payment_id)
                elif status in (PlategaService.CANCELED, PlategaService.FAILED):
                    await processor.handle_payment_cancelled(order.id, status)
                elif status == PlategaService.EXPIRED:
                    await processor.handle_payment_expired(order.id)

    async def _process_paid(self) -> None:
        async with async_session() as session:
            repo = Repository(session)
            processor = OrderProcessor(repo, self.steam, self.platega, self.bot)
            orders = await repo.get_paid_orders()
            for order in orders:
                await processor._process_steam_topup(order.id)
