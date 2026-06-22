from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class ChibanCandidate:
    chiban: str
    address: str
    distance_m: Optional[float] = None
    chiban_code: Optional[str] = None


@dataclass
class PropertyRecord:
    google_url: str
    latitude: float
    longitude: float
    chiban: str
    address: str
    word_path: str
    created_at: str
    id: Optional[int] = None

    @classmethod
    def new(
        cls,
        google_url: str,
        latitude: float,
        longitude: float,
        chiban: str,
        address: str,
        word_path: str,
    ) -> "PropertyRecord":
        return cls(
            google_url=google_url,
            latitude=latitude,
            longitude=longitude,
            chiban=chiban,
            address=address,
            word_path=word_path,
            created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )
