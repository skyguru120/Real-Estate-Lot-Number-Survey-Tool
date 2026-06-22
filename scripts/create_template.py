"""Create the sample Word template for docxtpl."""

from pathlib import Path

from docx import Document


def create_template() -> None:
    template_dir = Path(__file__).resolve().parent.parent / "templates"
    template_dir.mkdir(parents=True, exist_ok=True)
    output_path = template_dir / "chiban_report.docx"

    doc = Document()
    doc.add_heading("地番調査報告書", level=1)
    doc.add_paragraph("作成日時: {{ created_at }}")
    doc.add_paragraph("")

    table = doc.add_table(rows=6, cols=2)
    table.style = "Table Grid"
    rows = [
        ("住所", "{{ address }}"),
        ("地番", "{{ chiban }}"),
        ("緯度", "{{ latitude }}"),
        ("経度", "{{ longitude }}"),
        ("GoogleマップURL", "{{ google_url }}"),
        ("備考", ""),
    ]
    for i, (label, value) in enumerate(rows):
        table.rows[i].cells[0].text = label
        table.rows[i].cells[1].text = value

    doc.add_paragraph("")
    doc.add_paragraph("※ 本書類は地番調査ツールにより自動生成されました。")

    doc.save(str(output_path))
    print(f"Template created: {output_path}")


if __name__ == "__main__":
    create_template()
