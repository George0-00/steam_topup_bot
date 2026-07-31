import logging
from dataclasses import dataclass

import httpx

logger = logging.getLogger(__name__)

PLATEGA_BASE_URL = "https://app.platega.io"


@dataclass
class PaymentResult:
    transaction_id: str
    status: str
    url: str


class PlategaService:
    CONFIRMED = "CONFIRMED"
    CANCELED = "CANCELED"
    PENDING = "PENDING"
    EXPIRED = "EXPIRED"
    FAILED = "FAILED"
    CHARGEBACKED = "CHARGEBACKED"

    def __init__(self, merchant_id: str, secret: str) -> None:
        self.merchant_id = merchant_id
        self.secret = secret

    @property
    def _headers(self) -> dict[str, str]:
        return {
            "X-MerchantId": self.merchant_id,
            "X-Secret": self.secret,
            "Content-Type": "application/json",
        }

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
        body = {
            "paymentDetails": {"amount": amount, "currency": currency},
            "description": description,
            "return": return_url,
            "failedUrl": failed_url,
            "payload": payload,
            "metadata": {"userId": user_id, "userName": user_name},
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{PLATEGA_BASE_URL}/v2/transaction/process",
                json=body,
                headers=self._headers,
            )
            response.raise_for_status()
            data = response.json()
            return PaymentResult(
                transaction_id=data["transactionId"],
                status=data["status"],
                url=data["url"],
            )

    async def get_transaction_status(self, transaction_id: str) -> str:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                f"{PLATEGA_BASE_URL}/transaction/{transaction_id}",
                headers=self._headers,
            )
            response.raise_for_status()
            data = response.json()
            return data.get("status", self.PENDING)

    def verify_callback_headers(self, merchant_id: str, secret: str) -> bool:
        return merchant_id == self.merchant_id and secret == self.secret
