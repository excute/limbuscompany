#!/usr/bin/env python3
"""Refine raw wiki dungeon theme card pack data into deterministic markdown.

Extraction rules:
- Find the main table titled '이름과 거미의 거울 테마 카드팩 목록'
- Extract card pack name, normal appearance floors, hard appearance floors
- Preserve source order
- Skip the 히든 카드팩 and 평행중첩 EXTREME 모드 전용 tables
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT_PATH = ROOT / "data/raw/dungeon-7-r152.txt"
DEFAULT_OUTPUT_PATH = ROOT / "data/refined/dungeon-7-r152.md"
DEFAULT_TITLE = "이름과 거미의 거울 테마 카드팩 목록"

SECTION_SEPARATOR_PATTERN = re.compile(r"<-\d+>")
COLOR_WRAPPER_PATTERN = re.compile(r"\{\{\{#[0-9a-fA-F]+\s*'''([^']+)'''\s*\}\}\}")
BOLD_PATTERN = re.compile(r"'''([^']+)'''")


def clean_name(text: str) -> str:
    value = text.strip()
    # Remove table cell style attributes like <bgcolor=#423231> at start of cell
    value = re.sub(r"^(<[^>]+>\s*)+", "", value)
    # Remove color wrappers like {{{#af241c '''name'''}}}
    value = COLOR_WRAPPER_PATTERN.sub(r"\1", value)
    # Repeat to handle nested wrappers
    prev = None
    while prev != value:
        prev = value
        value = re.sub(r"\{\{\{#[0-9a-fA-F]+\s*'''([^']+)'''\s*\}\}\}", r"\1", value)
    # Remove remaining {{{ ... }}} blocks
    value = re.sub(r"\{\{\{[^}]*\}\}\}", "", value)
    # Remove bold markup
    value = value.replace("'''", "")
    # Remove wiki links
    value = re.sub(r"\[\[[^\]]+\]\]", "", value)
    # Normalize whitespace
    value = re.sub(r"\s+", " ", value).strip()
    return value


def clean_floor_value(text: str) -> str:
    value = text.strip()
    # Remove wiki links and markup
    value = re.sub(r"\[\[[^\]]*\]\]", "", value)
    value = re.sub(r"\{\{\{[^}]*\}\}\}", "", value)
    value = value.replace("[br]", " ").replace("'''", "")
    value = re.sub(r"\[\*[^\]]*\]", "", value)
    value = re.sub(r"<[^>]+>", "", value)
    value = re.sub(r"\s+", " ", value).strip()
    if not value or value == "-":
        return "없음"
    return value


def is_section_separator(line: str) -> bool:
    """Check if the row is a title, column header, or group separator row."""
    stripped = line.strip()
    if not stripped.startswith("||"):
        return False
    # Column header row has rowbgcolor attribute (the header of the table)
    if "rowbgcolor" in stripped and "'''카드팩 이름'''" in stripped:
        return True
    # Section separator rows use colspan syntax like <-7> and have no card pack data
    if SECTION_SEPARATOR_PATTERN.search(stripped):
        # Contains a colspan marker — likely a header row
        if "'''카드팩 이름'''" in stripped:
            return True
        if "{{{+2" in stripped:
            return True
        # Check it does not contain chapter info like 장 (1장, 2장...)
        if "장" not in stripped and "층" not in stripped:
            return True
    return False


def parse_pack_row(line: str) -> tuple[str, str, str] | None:
    """Parse a card pack table row.

    Returns (name, normal_floor, hard_floor) or None if not a data row.
    """
    stripped = line.strip()
    if not stripped.startswith("||"):
        return None
    if is_section_separator(line):
        return None

    # Split into cells, preserving empty cells to keep column alignment
    # Remove leading/trailing '||' delimiters before splitting
    inner = stripped
    if inner.startswith("||"):
        inner = inner[2:]
    if inner.endswith("||"):
        inner = inner[:-2]
    cells = [c.strip() for c in inner.split("||")]

    if len(cells) < 4:
        return None

    # First cell should contain the card pack name wrapped in color markup
    name_cell = cells[0]
    if not (COLOR_WRAPPER_PATTERN.search(name_cell) or
            (BOLD_PATTERN.search(name_cell) and "rowbgcolor" not in name_cell)):
        return None

    name = clean_name(name_cell)
    if not name:
        return None

    # Normal floor is the 3rd cell (index 2), hard floor is the 4th (index 3)
    normal_floor = clean_floor_value(cells[2])
    hard_floor = clean_floor_value(cells[3])

    return name, normal_floor, hard_floor


def refine(input_path: Path, title: str) -> str:
    raw_lines = input_path.read_text(encoding="utf-8").splitlines()

    # Find the main table bounds
    table_start = None
    table_end = None
    for i, line in enumerate(raw_lines):
        if title in line and table_start is None:
            table_start = i
            continue
        if table_start is not None and i > table_start:
            if "히든 카드팩" in line or "평행중첩 EXTREME 모드 전용" in line:
                table_end = i
                break

    if table_start is None:
        raise ValueError(f"Table title '{title}' not found in {input_path}")

    table_lines = raw_lines[table_start:table_end]

    packs: list[tuple[str, str, str]] = []
    # Multi-line rows: the first line of a pack row starts with ||<bgcolor=...>
    # Continuation lines (for multi-boss rows) start with [[
    # We only need name/normal/hard from the first row of each pack entry

    for line in table_lines:
        result = parse_pack_row(line)
        if result is not None:
            packs.append(result)

    out_lines = [f"# {title}", ""]
    for name, normal_floor, hard_floor in packs:
        out_lines.append(f"## {name}")
        out_lines.append(f"- 일반 출현 층: {normal_floor}")
        out_lines.append(f"- 하드 출현 층: {hard_floor}")
        out_lines.append("")

    return "\n".join(out_lines).rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Refine wiki raw dungeon data into deterministic markdown.",
    )
    parser.add_argument(
        "--input",
        default=str(DEFAULT_INPUT_PATH),
        help="Path to raw wiki source text file.",
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT_PATH),
        help="Path to output refined markdown file.",
    )
    parser.add_argument(
        "--title",
        default=DEFAULT_TITLE,
        help="Markdown H1 title and table title to search for.",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    content = refine(input_path=input_path, title=args.title)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    print(f"Written: {output_path}")


if __name__ == "__main__":
    main()
