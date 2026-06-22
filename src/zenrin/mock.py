from src.models import ChibanCandidate


def search_chiban_mock(latitude: float, longitude: float) -> list[ChibanCandidate]:
    """Return demo 地番 candidates when Zenrin API credentials are not configured."""
    base_address = _guess_address_from_coords(latitude, longitude)
    return [
        ChibanCandidate(
            chiban="1-1",
            address=f"{base_address}1丁目1番1号",
            distance_m=12.5,
            chiban_code="MOCK001",
        ),
        ChibanCandidate(
            chiban="1-2",
            address=f"{base_address}1丁目1番2号",
            distance_m=28.3,
            chiban_code="MOCK002",
        ),
    ]


def _guess_address_from_coords(latitude: float, longitude: float) -> str:
    if 35.6 <= latitude <= 35.8 and 139.6 <= longitude <= 139.9:
        return "東京都千代田区丸の内"
    if 34.6 <= latitude <= 34.8 and 135.4 <= longitude <= 135.6:
        return "大阪府大阪市北区梅田"
    return f"（デモ）緯度{latitude:.4f} 経度{longitude:.4f} 付近"
