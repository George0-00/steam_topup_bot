from config.settings import get_settings
from db.repository import Repository


class SettingsService:
    COMMISSION_KEY = "commission_percent"
    MIN_AMOUNT_KEY = "min_amount"
    MAX_AMOUNT_KEY = "max_amount"
    CURRENCY_KEY = "currency"

    def __init__(self, repo: Repository) -> None:
        self.repo = repo
        self.defaults = get_settings()

    async def get_commission_percent(self) -> float:
        value = await self.repo.get_setting(self.COMMISSION_KEY, str(self.defaults.default_commission_percent))
        return float(value)

    async def get_min_amount(self) -> float:
        value = await self.repo.get_setting(self.MIN_AMOUNT_KEY, str(self.defaults.default_min_amount))
        return float(value)

    async def get_max_amount(self) -> float:
        value = await self.repo.get_setting(self.MAX_AMOUNT_KEY, str(self.defaults.default_max_amount))
        return float(value)

    async def get_currency(self) -> str:
        return await self.repo.get_setting(self.CURRENCY_KEY, self.defaults.default_currency)

    async def calculate_total(self, amount: float) -> tuple[float, float]:
        commission_percent = await self.get_commission_percent()
        commission = round(amount * commission_percent / 100, 2)
        total = round(amount + commission, 2)
        return commission, total

    async def validate_amount(self, amount: float) -> str | None:
        min_amount = await self.get_min_amount()
        max_amount = await self.get_max_amount()
        if amount < min_amount:
            return f"min_amount:{min_amount}"
        if amount > max_amount:
            return f"max_amount:{max_amount}"
        return None

    async def set_commission_percent(self, value: float) -> None:
        await self.repo.set_setting(self.COMMISSION_KEY, str(value))

    async def set_min_amount(self, value: float) -> None:
        await self.repo.set_setting(self.MIN_AMOUNT_KEY, str(value))

    async def set_max_amount(self, value: float) -> None:
        await self.repo.set_setting(self.MAX_AMOUNT_KEY, str(value))
