from datetime import datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from db.models import BotSetting, OperationLog, Order, OrderStatus, User


class Repository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_or_create_user(
        self, telegram_id: int, username: str | None = None, language: str = "ru"
    ) -> User:
        result = await self.session.execute(select(User).where(User.telegram_id == telegram_id))
        user = result.scalar_one_or_none()
        if user:
            if username and user.username != username:
                user.username = username
            return user
        user = User(telegram_id=telegram_id, username=username, language=language)
        self.session.add(user)
        await self.session.flush()
        return user

    async def set_user_language(self, telegram_id: int, language: str) -> None:
        await self.session.execute(
            update(User).where(User.telegram_id == telegram_id).values(language=language)
        )

    async def get_user_by_telegram_id(self, telegram_id: int) -> User | None:
        result = await self.session.execute(select(User).where(User.telegram_id == telegram_id))
        return result.scalar_one_or_none()

    async def create_order(
        self,
        user_id: int,
        steam_login: str,
        steam_region: str | None,
        amount: float,
        commission: float,
        total_amount: float,
        currency: str,
    ) -> Order:
        order = Order(
            user_id=user_id,
            steam_login=steam_login,
            steam_region=steam_region,
            amount=amount,
            commission=commission,
            total_amount=total_amount,
            currency=currency,
            status=OrderStatus.PENDING_PAYMENT.value,
        )
        self.session.add(order)
        await self.session.flush()
        return order

    async def get_order(self, order_id: int) -> Order | None:
        result = await self.session.execute(
            select(Order).options(joinedload(Order.user)).where(Order.id == order_id)
        )
        return result.scalar_one_or_none()

    async def get_order_by_payment_id(self, payment_id: str) -> Order | None:
        result = await self.session.execute(
            select(Order).options(joinedload(Order.user)).where(Order.payment_id == payment_id)
        )
        return result.scalar_one_or_none()

    async def update_order_payment(
        self, order_id: int, payment_id: str, payment_url: str
    ) -> None:
        await self.session.execute(
            update(Order)
            .where(Order.id == order_id)
            .values(payment_id=payment_id, payment_url=payment_url)
        )

    async def mark_order_paid(self, order_id: int) -> bool:
        """Atomically mark order as paid. Returns False if already processed."""
        result = await self.session.execute(
            update(Order)
            .where(Order.id == order_id, Order.status == OrderStatus.PENDING_PAYMENT.value)
            .values(status=OrderStatus.PAID.value, paid_at=datetime.now(timezone.utc))
        )
        return result.rowcount > 0

    async def mark_order_processing(self, order_id: int) -> bool:
        result = await self.session.execute(
            update(Order)
            .where(Order.id == order_id, Order.status == OrderStatus.PAID.value)
            .values(status=OrderStatus.PROCESSING.value)
        )
        return result.rowcount > 0

    async def mark_order_completed(self, order_id: int, steam_order_id: str) -> None:
        await self.session.execute(
            update(Order)
            .where(Order.id == order_id)
            .values(
                status=OrderStatus.COMPLETED.value,
                steam_order_id=steam_order_id,
                completed_at=datetime.now(timezone.utc),
            )
        )

    async def mark_order_failed(self, order_id: int, error: str) -> None:
        await self.session.execute(
            update(Order)
            .where(Order.id == order_id)
            .values(status=OrderStatus.FAILED.value, error_message=error)
        )

    async def mark_order_cancelled(self, order_id: int) -> None:
        await self.session.execute(
            update(Order)
            .where(Order.id == order_id)
            .values(status=OrderStatus.CANCELLED.value)
        )

    async def mark_order_expired(self, order_id: int) -> None:
        await self.session.execute(
            update(Order)
            .where(Order.id == order_id, Order.status == OrderStatus.PENDING_PAYMENT.value)
            .values(status=OrderStatus.EXPIRED.value)
        )

    async def set_order_status(self, order_id: int, status: str) -> None:
        await self.session.execute(update(Order).where(Order.id == order_id).values(status=status))

    async def get_user_orders(self, user_id: int, limit: int = 10) -> list[Order]:
        result = await self.session.execute(
            select(Order).where(Order.user_id == user_id).order_by(Order.created_at.desc()).limit(limit)
        )
        return list(result.scalars().all())

    async def get_all_orders(self, limit: int = 50, offset: int = 0) -> list[Order]:
        result = await self.session.execute(
            select(Order).order_by(Order.created_at.desc()).limit(limit).offset(offset)
        )
        return list(result.scalars().all())

    async def get_orders_by_status(self, status: str, limit: int = 50) -> list[Order]:
        result = await self.session.execute(
            select(Order).where(Order.status == status).order_by(Order.created_at.desc()).limit(limit)
        )
        return list(result.scalars().all())

    async def get_pending_payment_orders(self) -> list[Order]:
        result = await self.session.execute(
            select(Order).where(Order.status == OrderStatus.PENDING_PAYMENT.value, Order.payment_id.isnot(None))
        )
        return list(result.scalars().all())

    async def get_paid_orders(self) -> list[Order]:
        result = await self.session.execute(select(Order).where(Order.status == OrderStatus.PAID.value))
        return list(result.scalars().all())

    async def get_setting(self, key: str, default: str = "") -> str:
        result = await self.session.execute(select(BotSetting).where(BotSetting.key == key))
        row = result.scalar_one_or_none()
        return row.value if row else default

    async def set_setting(self, key: str, value: str) -> None:
        result = await self.session.execute(select(BotSetting).where(BotSetting.key == key))
        row = result.scalar_one_or_none()
        if row:
            row.value = value
        else:
            self.session.add(BotSetting(key=key, value=value))

    async def log_operation(self, action: str, details: str | None = None, order_id: int | None = None) -> None:
        self.session.add(OperationLog(order_id=order_id, action=action, details=details))

    async def count_orders(self) -> int:
        result = await self.session.execute(select(func.count()).select_from(Order))
        return result.scalar_one()

    async def count_users(self) -> int:
        result = await self.session.execute(select(func.count()).select_from(User))
        return result.scalar_one()

    async def count_users_since(self, since: datetime) -> int:
        result = await self.session.execute(
            select(func.count()).select_from(User).where(User.created_at >= since)
        )
        return result.scalar_one()

    async def sum_turnover(self) -> float:
        result = await self.session.execute(
            select(func.coalesce(func.sum(Order.total_amount), 0.0)).where(
                Order.status == OrderStatus.COMPLETED.value
            )
        )
        return float(result.scalar_one())

    async def sum_profit(self) -> float:
        result = await self.session.execute(
            select(func.coalesce(func.sum(Order.commission), 0.0)).where(
                Order.status == OrderStatus.COMPLETED.value
            )
        )
        return float(result.scalar_one())

    async def get_all_user_telegram_ids(self) -> list[int]:
        result = await self.session.execute(select(User.telegram_id))
        return list(result.scalars().all())
