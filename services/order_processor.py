import logging

from aiogram import Bot

from db.models import OrderStatus
from db.repository import Repository
from services.platega import PlategaService
from services.steam import SteamService

logger = logging.getLogger(__name__)


class OrderProcessor:
    """Handles post-payment Steam top-up with idempotency guards."""

    def __init__(
        self,
        repo: Repository,
        steam: SteamService,
        platega: PlategaService,
        bot: Bot | None = None,
    ) -> None:
        self.repo = repo
        self.steam = steam
        self.platega = platega
        self.bot = bot

    async def handle_payment_confirmed(self, order_id: int, payment_id: str) -> None:
        order = await self.repo.get_order(order_id)
        if not order:
            logger.warning("Order %s not found for payment %s", order_id, payment_id)
            return

        if order.status in (OrderStatus.COMPLETED.value, OrderStatus.PROCESSING.value, OrderStatus.PAID.value):
            logger.info("Order %s already processed (status=%s), skipping", order_id, order.status)
            return

        if order.payment_id and order.payment_id != payment_id:
            logger.error("Payment ID mismatch for order %s", order_id)
            return

        marked = await self.repo.mark_order_paid(order_id)
        if not marked:
            logger.info("Order %s payment already marked, skipping duplicate", order_id)
            return

        await self.repo.log_operation("payment_confirmed", f"payment_id={payment_id}", order_id)
        await self.repo.session.commit()

        await self._process_steam_topup(order_id)

    async def handle_payment_cancelled(self, order_id: int, reason: str = "cancelled") -> None:
        order = await self.repo.get_order(order_id)
        if not order or order.status != OrderStatus.PENDING_PAYMENT.value:
            return
        await self.repo.mark_order_cancelled(order_id)
        await self.repo.log_operation("payment_cancelled", reason, order_id)
        await self.repo.session.commit()
        await self._notify_user(order.user.telegram_id, order_id, "payment_cancelled")

    async def handle_payment_expired(self, order_id: int) -> None:
        order = await self.repo.get_order(order_id)
        if not order or order.status != OrderStatus.PENDING_PAYMENT.value:
            return
        await self.repo.mark_order_expired(order_id)
        await self.repo.log_operation("payment_expired", None, order_id)
        await self.repo.session.commit()

    async def _process_steam_topup(self, order_id: int) -> None:
        order = await self.repo.get_order(order_id)
        if not order:
            return

        processing = await self.repo.mark_order_processing(order_id)
        if not processing:
            return

        await self.repo.log_operation("steam_topup_started", None, order_id)
        await self.repo.session.commit()

        try:
            result = await self.steam.topup(order.steam_login, order.amount, order_id)
            steam_order_id = str(result.get("order_id") or result.get("id") or order_id)
            await self.repo.mark_order_completed(order_id, steam_order_id)
            await self.repo.log_operation("steam_topup_completed", f"steam_order_id={steam_order_id}", order_id)
            await self.repo.session.commit()
            await self._notify_user(order.user.telegram_id, order_id, "order_completed")
        except Exception as exc:
            logger.exception("Steam top-up failed for order %s", order_id)
            await self.repo.mark_order_failed(order_id, str(exc))
            await self.repo.log_operation("steam_topup_failed", str(exc), order_id)
            await self.repo.session.commit()
            await self._notify_user(order.user.telegram_id, order_id, "order_failed")

    async def manual_complete(self, order_id: int) -> bool:
        order = await self.repo.get_order(order_id)
        if not order:
            return False
        if order.status == OrderStatus.COMPLETED.value:
            return False
        await self.repo.mark_order_paid(order_id)
        await self.repo.session.commit()
        await self._process_steam_topup(order_id)
        return True

    async def manual_cancel(self, order_id: int) -> bool:
        order = await self.repo.get_order(order_id)
        if not order or order.status == OrderStatus.COMPLETED.value:
            return False
        await self.repo.mark_order_cancelled(order_id)
        await self.repo.log_operation("manual_cancel", None, order_id)
        await self.repo.session.commit()
        return True

    async def _notify_user(self, telegram_id: int, order_id: int, event: str) -> None:
        if not self.bot:
            return
        from bot.locales import get_text

        user = await self.repo.get_user_by_telegram_id(telegram_id)
        lang = user.language if user else "ru"
        text = get_text(f"notify.{event}", lang, order_id=order_id)
        try:
            await self.bot.send_message(telegram_id, text)
        except Exception as exc:
            logger.warning("Failed to notify user %s: %s", telegram_id, exc)
