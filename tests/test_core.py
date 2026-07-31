"""Unit tests — no tokens or network required."""

import asyncio
import unittest

from services.mocks import MockPlategaService, MockSteamService
from services.steam import SteamService


class SteamParsingTest(unittest.TestCase):
    def test_plain_login(self) -> None:
        self.assertEqual(SteamService.parse_login("my_steam_login"), "my_steam_login")

    def test_profile_url(self) -> None:
        self.assertEqual(
            SteamService.parse_login("https://steamcommunity.com/id/MyProfile"),
            "MyProfile",
        )

    def test_invalid(self) -> None:
        self.assertIsNone(SteamService.parse_login("!!!"))


class MockServicesTest(unittest.IsolatedAsyncioTestCase):
    async def test_mock_payment_flow(self) -> None:
        platega = MockPlategaService()
        steam = MockSteamService()

        account = await steam.resolve_account("testuser")
        self.assertTrue(account.valid)

        payment = await platega.create_payment(
            amount=105.0,
            currency="RUB",
            description="test",
            payload="1",
            return_url="https://example.test",
            failed_url="https://example.test",
            user_id="1",
            user_name="test",
        )
        self.assertEqual(payment.status, "PENDING")

        platega.set_status(payment.transaction_id, "CONFIRMED")
        status = await platega.get_transaction_status(payment.transaction_id)
        self.assertEqual(status, "CONFIRMED")

        result = await steam.topup("testuser", 100.0, 1)
        self.assertIn("order_id", result)


if __name__ == "__main__":
    unittest.main()
