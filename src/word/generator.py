import re
from datetime import datetime
from pathlib import Path

from docxtpl import DocxTemplate

from src import config


class WordGeneratorError(Exception):
    pass


def generate_word_document(
    address: str,
    chiban: str,
    latitude: float,
    longitude: float,
    google_url: str,
) -> Path:
    if not config.TEMPLATE_PATH.exists():
        raise WordGeneratorError(
            f"テンプレートが見つかりません: {config.TEMPLATE_PATH}\n"
            "python scripts/create_template.py を実行してください。"
        )

    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    context = {
        "address": address,
        "chiban": chiban,
        "latitude": f"{latitude:.6f}",
        "longitude": f"{longitude:.6f}",
        "google_url": google_url,
        "created_at": created_at,
    }

    doc = DocxTemplate(str(config.TEMPLATE_PATH))
    doc.render(context)

    safe_chiban = re.sub(r'[\\/:*?"<>|]', "_", chiban)
    filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{safe_chiban}.docx"
    output_path = config.OUTPUT_DIR / filename
    doc.save(str(output_path))
    return output_path
