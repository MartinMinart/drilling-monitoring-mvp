"""Генерация минимальных PDF-заглушек руководств (без внешних зависимостей).

Запуск из корня репозитория:

    python scripts/generate_manuals.py
"""
from pathlib import Path

MANUALS_DIR = Path(__file__).resolve().parent.parent / "app" / "static" / "manuals"

MANUALS = {
    "pump_unbt950.pdf": ("UNBT-950L", "SN-001"),
    "pump_de250.pdf": ("Derrick Premium 250 / GSHN DE 250", "SN-003"),
    "pump_shn150.pdf": ("SHN-150", "SN-005"),
}


def _escape(text: str) -> str:
    """Экранировать строку для PDF-литерала."""
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf(title: str, serial_no: str) -> bytes:
    """Собрать валидный одностраничный PDF с текстом-заглушкой."""
    lines = [
        "Pump manual - placeholder",
        title,
        f"Serial {serial_no} - drilling pump",
        "Demo stub. Full document will be added later.",
    ]
    stream_lines = ["BT", "/F1 16 Tf", "72 760 Td"]
    for index, line in enumerate(lines):
        if index:
            stream_lines.append("0 -26 Td")
        stream_lines.append(f"({_escape(line)}) Tj")
    stream_lines.append("ET")
    stream = "\n".join(stream_lines).encode("ascii")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n"
        + stream
        + b"\nendstream",
    ]

    parts = [b"%PDF-1.4\n"]
    offsets = [0]
    for number, body in enumerate(objects, start=1):
        offsets.append(sum(len(part) for part in parts))
        parts.append(f"{number} 0 obj\n".encode("ascii") + body + b"\nendobj\n")

    xref_offset = sum(len(part) for part in parts)
    xref = [f"xref\n0 {len(objects) + 1}\n".encode("ascii"), b"0000000000 65535 f \n"]
    for offset in offsets[1:]:
        xref.append(f"{offset:010d} 00000 n \n".encode("ascii"))
    trailer = (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n"
    ).encode("ascii")
    return b"".join(parts + xref + [trailer])


def main() -> None:
    """Сгенерировать три PDF-заглушки для насосного блока."""
    MANUALS_DIR.mkdir(parents=True, exist_ok=True)
    expected = set(MANUALS)
    for old_pdf in MANUALS_DIR.glob("*.pdf"):
        if old_pdf.name not in expected:
            old_pdf.unlink()
    for filename, (title, serial_no) in MANUALS.items():
        path = MANUALS_DIR / filename
        path.write_bytes(build_pdf(title, serial_no))
        print(f"Generated {path.name} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
