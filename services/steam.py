import logging
import re
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx

logger = logging.getLogger(__name__)

STEAM_LOGIN_PATTERN = re.compile(r"^[a-zA-Z0-9_]{3,32}$")
STEAM_PROFILE_PATTERN = re.compile(
    r"(?:https?://)?(?:www\.)?steamcommunity\.com/(?:id|profiles)/([^/?#]+)/?",
    re.IGNORECASE,
)
STEAM_VANITY_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{3,32}$")


@dataclass
class SteamAccountInfo:
    login: str
    region: str | None = None
    valid: bool = True
    error: str | None = None


class SteamService:
    """Client for Steam account validation and top-up via external provider API."""

    def __init__(self, api_url: str, api_key: str) -> None:
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key

    @staticmethod
    def parse_login(raw: str) -> str | None:
        raw = raw.strip()
        if STEAM_LOGIN_PATTERN.match(raw):
            return raw
        match = STEAM_PROFILE_PATTERN.search(raw)
        if match:
            return match.group(1)
        if STEAM_VANITY_PATTERN.match(raw):
            return raw
        return None

    async def resolve_account(self, login_or_url: str) -> SteamAccountInfo:
        login = self.parse_login(login_or_url)
        if not login:
            return SteamAccountInfo(login=login_or_url, valid=False, error="invalid_login")

        if not self.api_url or not self.api_key:
            return SteamAccountInfo(login=login, region=None, valid=True)

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    f"{self.api_url}/account/check",
                    json={"login": login},
                    headers={"Authorization": f"Bearer {self.api_key}"},
                )
                response.raise_for_status()
                data = response.json()
                if not data.get("valid", True):
                    return SteamAccountInfo(
                        login=login,
                        valid=False,
                        error=data.get("error", "account_not_found"),
                    )
                return SteamAccountInfo(
                    login=data.get("login", login),
                    region=data.get("region"),
                    valid=True,
                )
        except httpx.HTTPError as exc:
            logger.warning("Steam account check failed for %s: %s", login, exc)
            return SteamAccountInfo(login=login, region=None, valid=True)

    async def topup(self, login: str, amount: float, order_id: int) -> dict:
        if not self.api_url or not self.api_key:
            raise RuntimeError("Steam API is not configured")

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.api_url}/topup",
                json={"login": login, "amount": amount, "external_id": str(order_id)},
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            response.raise_for_status()
            return response.json()

    async def get_topup_status(self, steam_order_id: str) -> dict:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                f"{self.api_url}/topup/{steam_order_id}",
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            response.raise_for_status()
            return response.json()
