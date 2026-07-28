#!/usr/bin/env python3
"""Generate dungeon card pack JSON file from refined dungeon markdown.

Reads data/refined/dungeon-*.md and produces data/json/dungeon-*.json.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT_PATH = ROOT / "data/refined/dungeon-7-r152.md"
DEFAULT_OUTPUT_PATH = ROOT / "data/json/dungeon-7-r152.json"


def parse_refined_dungeon(path: Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    packs: list[dict] = []
    current: dict | None = None

    for line in lines:
        if line.startswith("## "):
            if current is not None:
                packs.append(current)
            current = {"name": line[3:].strip()}
            continue
        if current is not None and line.startswith("- "):
            content = line[2:].strip()
            if ": " in content:
                key, _, val = content.partition(": ")
                current[key.strip()] = val.strip()

    if current is not None:
        packs.append(current)

    return packs


def convert_file(input_path: Path, output_path: Path) -> None:
    packs = parse_refined_dungeon(input_path)
    items = [
        {
            "name": p["name"],
            "normal_floors": p.get("일반 출현 층", "없음"),
            "hard_floors": p.get("하드 출현 층", "없음"),
        }
        for p in packs
    ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(items, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Written: {output_path} ({len(items)} packs)")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate dungeon card pack JSON from refined markdown.",
    )
    parser.add_argument(
        "--input",
        default=str(DEFAULT_INPUT_PATH),
        help="Path to refined dungeon markdown file.",
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT_PATH),
        help="Output JSON file path.",
    )
    args = parser.parse_args()
    convert_file(Path(args.input), Path(args.output))


if __name__ == "__main__":
    main()
