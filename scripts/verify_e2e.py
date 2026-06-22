"""End-to-end verification script (no GUI)."""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.history.repository import HistoryRepository
from src.maps.google_url import parse_google_maps_url
from src.models import PropertyRecord
from src.word.generator import generate_word_document
from src.zenrin.client import ZenrinClient


def main() -> None:
    url = "https://www.google.com/maps/@35.681406,139.767132,17z"
    lat, lng = parse_google_maps_url(url)
    print(f"1. URL parsed: lat={lat}, lng={lng}")

    zenrin = ZenrinClient()
    assert zenrin.is_mock_mode, "Expected mock mode without API keys"
    candidates = zenrin.search_by_coordinates(lat, lng)
    print(f"2. Mock chiban search: {len(candidates)} candidates")
    candidate = candidates[0]
    print(f"   -> {candidate.chiban} / {candidate.address}")

    word_path = generate_word_document(
        candidate.address, candidate.chiban, lat, lng, url
    )
    print(f"3. Word generated: {word_path}")
    assert word_path.exists(), "Word file not created"

    repo = HistoryRepository()
    record = PropertyRecord.new(
        google_url=url,
        latitude=lat,
        longitude=lng,
        chiban=candidate.chiban,
        address=candidate.address,
        word_path=str(word_path),
    )
    saved = repo.save(record)
    print(f"4. History saved: id={saved.id}")

    batch_path = Path(__file__).parent.parent / "sample_batch.csv"
    batch_count = 0
    with open(batch_path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            rlat, rlng = (
                parse_google_maps_url(row["google_url"])
                if row.get("google_url")
                else (float(row["latitude"]), float(row["longitude"]))
            )
            rc = zenrin.search_by_coordinates(rlat, rlng)[0]
            wp = generate_word_document(rc.address, rc.chiban, rlat, rlng, row.get("google_url", ""))
            repo.save(
                PropertyRecord.new(
                    google_url=row.get("google_url", ""),
                    latitude=rlat,
                    longitude=rlng,
                    chiban=rc.chiban,
                    address=rc.address,
                    word_path=str(wp),
                )
            )
            batch_count += 1
    print(f"5. Batch CSV processed: {batch_count} rows")

    total = len(repo.list_all())
    print(f"6. Total history records: {total}")
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
