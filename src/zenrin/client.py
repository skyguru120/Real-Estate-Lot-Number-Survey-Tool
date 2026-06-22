import base64
import urllib.parse
import webbrowser

import requests

from src import config
from src.models import ChibanCandidate
from src.zenrin.mock import search_chiban_mock


class ZenrinApiError(Exception):
    pass


class ZenrinClient:
    def __init__(self) -> None:
        self._token: str | None = None

    @property
    def is_mock_mode(self) -> bool:
        return config.ZENRIN_MOCK_MODE

    def search_by_coordinates(
        self, latitude: float, longitude: float
    ) -> list[ChibanCandidate]:
        if self.is_mock_mode:
            return search_chiban_mock(latitude, longitude)

        token = self._get_token()
        url = f"{config.ZENRIN_API_BASE}/search/bm_address"
        headers = {
            "x-api-key": config.ZENRIN_API_KEY,
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        params = {
            "proximity": f"{longitude},{latitude},{config.ZENRIN_SEARCH_RADIUS_M}",
            "limit": "0,10",
            "datum": "JGD",
        }
        response = requests.post(
            url, headers=headers, data=urllib.parse.urlencode(params), timeout=30
        )
        if response.status_code != 200:
            raise ZenrinApiError(
                f"ゼンリンAPIエラー (HTTP {response.status_code}): {response.text}"
            )

        data = response.json()
        return self._parse_bm_address_response(data)

    def open_bluemap_in_browser(self, latitude: float, longitude: float) -> None:
        if config.ZENRIN_SALES_SUPPORT_URL:
            url = config.ZENRIN_SALES_SUPPORT_URL.format(
                latitude=latitude,
                longitude=longitude,
            )
        else:
            url = (
                f"https://www.zenrin.co.jp/product/category/bluemap/index.html"
                f"?lat={latitude}&lng={longitude}"
            )
        webbrowser.open(url)

    def get_sales_support_credentials(self) -> tuple[str, str] | None:
        if not (
            config.ZENRIN_SALES_SUPPORT_USER
            and config.ZENRIN_SALES_SUPPORT_PASSWORD
        ):
            return None
        return (
            config.ZENRIN_SALES_SUPPORT_USER,
            config.ZENRIN_SALES_SUPPORT_PASSWORD,
        )

    def _get_token(self) -> str:
        if self._token:
            return self._token

        auth = base64.b64encode(
            f"{config.ZENRIN_CLIENT_ID}:{config.ZENRIN_CLIENT_SECRET}".encode()
        ).decode()
        headers = {
            "Authorization": f"Basic {auth}",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        response = requests.post(
            f"{config.ZENRIN_AUTH_BASE}/oauth2/token",
            data=urllib.parse.urlencode({"grant_type": "client_credentials"}),
            headers=headers,
            timeout=30,
        )
        if response.status_code != 200:
            raise ZenrinApiError(
                f"ゼリン認証エラー (HTTP {response.status_code}): {response.text}"
            )

        self._token = response.json()["access_token"]
        return self._token

    def _parse_bm_address_response(self, data: dict) -> list[ChibanCandidate]:
        results: list[ChibanCandidate] = []
        items = data.get("result", {}).get("item", [])
        if isinstance(items, dict):
            items = [items]

        for item in items:
            parts = [
                item.get("address2", ""),
                item.get("address3", ""),
                item.get("address4", ""),
                item.get("address5", ""),
                item.get("address_detail1", ""),
                item.get("address_detail2", ""),
            ]
            address = "".join(p for p in parts if p)
            chiban = item.get("address_detail2", "") or item.get("address_detail1", "")
            if not chiban:
                continue

            distance = item.get("distance")
            results.append(
                ChibanCandidate(
                    chiban=chiban,
                    address=address,
                    distance_m=float(distance) if distance is not None else None,
                    chiban_code=item.get("address_detail_code2"),
                )
            )

        if not results:
            raise ZenrinApiError(
                "地番候補が見つかりませんでした。検索半径を広げるか、手動で確認してください。"
            )
        return results
