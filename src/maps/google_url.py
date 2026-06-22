import re
from urllib.parse import parse_qs, unquote, urlparse

import requests


class GoogleMapsUrlError(ValueError):
    pass


SHORT_URL_HOSTS = {"goo.gl", "maps.app.goo.gl"}


def parse_google_maps_url(url: str) -> tuple[float, float]:
    """Extract (latitude, longitude) from a Google Maps URL."""
    url = url.strip()
    if not url:
        raise GoogleMapsUrlError("URLが空です。")

    parsed = urlparse(url)
    if _is_short_google_maps_url(parsed):
        url = _expand_short_url(url)
        parsed = urlparse(url)

    at_match = re.search(r"@(-?\d+\.?\d*),(-?\d+\.?\d*)", url)
    if at_match:
        lat, lng = float(at_match.group(1)), float(at_match.group(2))
        return lat, lng

    query = parse_qs(parsed.query)

    for key in ("q", "query", "ll", "center"):
        if key in query:
            coords = _parse_coord_pair(query[key][0])
            if coords:
                return coords

    if "place" in parsed.path:
        path_coords = re.search(r"(-?\d+\.?\d*),(-?\d+\.?\d*)", unquote(parsed.path))
        if path_coords:
            return float(path_coords.group(1)), float(path_coords.group(2))

    data_match = re.search(r"!3d(-?\d+\.?\d*)!4d(-?\d+\.?\d*)", url)
    if data_match:
        return float(data_match.group(1)), float(data_match.group(2))

    data_lng_lat_match = re.search(r"!2d(-?\d+\.?\d*)!3d(-?\d+\.?\d*)", url)
    if data_lng_lat_match:
        return float(data_lng_lat_match.group(2)), float(data_lng_lat_match.group(1))

    if "placelists/list" in parsed.path or "!11m2" in url:
        raise GoogleMapsUrlError(
            "GoogleマップのリストURLです。Googleマップ上で対象地点をクリックまたは選択して座標を取得してください。"
        )

    raise GoogleMapsUrlError(
        "URLから座標を取得できませんでした。緯度・経度を直接入力してください。"
    )


def _is_short_google_maps_url(parsed_url) -> bool:
    host = parsed_url.netloc.lower()
    path = parsed_url.path.lower()
    return host in SHORT_URL_HOSTS or (host == "goo.gl" and path.startswith("/maps"))


def _expand_short_url(url: str) -> str:
    try:
        response = requests.get(
            url,
            allow_redirects=True,
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise GoogleMapsUrlError(
            "短縮URLを展開できませんでした。ネットワークを確認するか、完全なURLをコピーしてください。"
        ) from exc

    return response.url


def _parse_coord_pair(value: str) -> tuple[float, float] | None:
    value = unquote(value).strip()
    match = re.match(r"^(-?\d+\.?\d*)\s*,\s*(-?\d+\.?\d*)$", value)
    if match:
        return float(match.group(1)), float(match.group(2))
    return None


def build_google_maps_url(latitude: float, longitude: float) -> str:
    return f"https://www.google.com/maps?q={latitude},{longitude}"
