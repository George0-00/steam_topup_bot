import uuid

from services.platega import PaymentResult, PlategaService


class MockPlategaService(PlategaService):
    """Platega stub for local testing without API keys."""

    def __init__(self) -> None:
        super().__init__(merchant_id="dev-merchant", secret="dev-secret")
        self.transactions: dict[str, str] = {}
        self.auto_confirm: bool = False

    async def create_payment(
        self,
        amount: float,
        currency: str,
        description: str,
        payload: str,
        return_url: str,
        failed_url: str,
        user_id: str,
        user_name: str,
    ) -> PaymentResult:
        tx_id = str(uuid.uuid4())
        status = self.CONFIRMED if self.auto_confirm else self.PENDING
        self.transactions[tx_id] = status
        return PaymentResult(
            transaction_id=tx_id,
            status=status,
            url=f"https://pay.example.test/mock?id={tx_id}",
        )

    async def get_transaction_status(self, transaction_id: str) -> str:
        return self.transactions.get(transaction_id, self.PENDING)

    def set_status(self, transaction_id: str, status: str) -> None:
        self.transactions[transaction_id] = status


class MockSteamService:
    """Steam provider stub for local testing."""

    def __init__(self) -> None:
        self.topups: list[dict] = []

    async def resolve_account(self, login_or_url: str):
        from services.steam import SteamAccountInfo, SteamService

        login = SteamService.parse_login(login_or_url)
        if not login:
            return SteamAccountInfo(login=login_or_url, valid=False, error="invalid_login")
        return SteamAccountInfo(login=login, region="RU", valid=True)

    async def topup(self, login: str, amount: float, order_id: int) -> dict:
        record = {"login": login, "amount": amount, "order_id": order_id}
        self.topups.append(record)
        return {"order_id": f"mock-steam-{order_id}"}

    async def get_topup_status(self, steam_order_id: str) -> dict:
        return {"id": steam_order_id, "status": "completed"}
