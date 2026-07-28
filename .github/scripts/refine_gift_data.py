#!/usr/bin/env python3
"""Refine raw wiki gift data into deterministic markdown.

Deterministic extraction rules:
- Build name/category map from the list table section under '== 목록 =='
- Extract per-gift detail fields from [anchor(...)] blocks
- Keep all original detail-table field labels and values in source order
- Remove wiki markup wrappers from names and values
- De-duplicate by gift name
- Sort by gift name (Korean lexical order via Python default unicode order)
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT_PATH = ROOT / "data/raw/gift-basic-7-keywords-r60.txt"
DEFAULT_OUTPUT_PATH = ROOT / "data/refined/gift-basic-7-keywords-r60.md"
DEFAULT_TITLE = "기본 7 키워드 기프트 목록"

ROMAN_TO_GRADE = {
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
}

CATEGORY_PATTERN = re.compile(r"\{\{\{\+3\s+'''([^']+)'''")
GRADE_PATTERN = re.compile(r"'''(I|II|III|IV)'''")
LINK_PATTERN = re.compile(r"\[\[([^\]|]+)\|([^\]]+)\]\]")
LINK_OPTIONAL_DISPLAY_PATTERN = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")
ANCHOR_PATTERN = re.compile(r"^\[anchor\((.+?)\)\]\s*$")

ALLOWED_FIELD_LABELS = {
    "연관",
    "등급",
    "조합식",
    "첫 등장",
    "강화 여부",
    "효과",
    "언어별 표기",
}


def clean_display_name(text: str) -> str:
    value = text.strip()
    value = re.sub(r"\{\{\{#[0-9a-fA-F]+\s*([^}]+)\}\}\}", r"\1", value)
    value = value.replace("'''", "")
    value = value.replace("''", "")
    value = value.replace("{{{", "").replace("}}}", "")
    value = re.sub(r"\s+", " ", value).strip()
    return value


def clean_markup(text: str) -> str:
    value = text
    value = value.replace("[br]", " / ")

    def replace_link(match: re.Match[str]) -> str:
        target = match.group(1).strip()
        display = match.group(2)
        if display is not None:
            return display.strip()
        tail = target.split("#")[-1]
        return tail.split("/")[-1].strip()

    value = LINK_OPTIONAL_DISPLAY_PATTERN.sub(replace_link, value)
    value = re.sub(r"\[include\([^\)]*\)\]", "", value)
    value = re.sub(r"\[\*.*?\]", "", value)

    # Strip color wrappers while preserving wrapped text.
    prev = None
    while prev != value:
        prev = value
        value = re.sub(r"\{\{\{#[0-9a-fA-F]+\s*([^{}]+)\}\}\}", r"\1", value)

    value = value.replace("'''", "")
    value = value.replace("''", "")
    value = value.replace("{{{", "").replace("}}}", "")
    value = re.sub(r"(?<!\S)[+-]\d+\s+", "", value)
    value = re.sub(r"<[^>]+>", "", value)
    value = re.sub(r"#+!\w+", "", value)
    value = re.sub(r"\s+", " ", value).strip()
    return value


def should_keep_link(target: str, display: str) -> bool:
    if target.startswith("파일:"):
        return False
    if "#" not in target:
        return False

    name = clean_display_name(display)
    if not name:
        return False

    # Exclude non-gift utility links if they slip in.
    if name in {"분홍색", "파란색", "초록색", "보라색", "붉은색"}:
        return False

    return True


def parse_list_mapping(lines: list[str]) -> dict[str, dict[str, object]]:
    in_list_section = False
    category = None
    grade = None
    gifts: dict[str, dict[str, object]] = {}

    for line in lines:
        if line.strip() == "== 목록 ==":
            in_list_section = True
            continue
        if in_list_section and line.startswith("=== "):
            break
        if not in_list_section:
            continue

        category_match = CATEGORY_PATTERN.search(line)
        if category_match:
            category = clean_display_name(category_match.group(1))

        grade_match = GRADE_PATTERN.search(line)
        if grade_match:
            grade = ROMAN_TO_GRADE[grade_match.group(1)]

        if category is None or grade is None:
            continue

        for target, display in LINK_PATTERN.findall(line):
            if not should_keep_link(target, display):
                continue
            name = clean_display_name(display)
            if name not in gifts:
                gifts[name] = {
                    "grade": grade,
                    "category": category,
                }

    return gifts


def parse_fields_from_block(block_lines: list[str]) -> list[tuple[str, str]]:
    rows = split_table_rows(block_lines)

    fields: list[tuple[str, str]] = []
    for row in rows:
        cells = [cell.strip() for cell in row.split("||") if cell.strip()]
        if len(cells) < 2:
            continue

        label_match = re.search(r"'''([^']+?)'''", cells[0])
        if label_match:
            label = clean_markup(label_match.group(1))
        else:
            label = clean_markup(cells[0])

        value = clean_markup(" || ".join(cells[1:]))
        if not label or not value:
            continue

        if label == "기프트 상세 정보":
            continue

        if label not in ALLOWED_FIELD_LABELS:
            continue

        if value == "불명":
            continue

        fields.append((label, value))

    deduped_fields: list[tuple[str, str]] = []
    seen = set()
    for label, value in fields:
        key = (label, value)
        if key in seen:
            continue
        seen.add(key)
        deduped_fields.append((label, value))

    return deduped_fields


def split_table_rows(block_lines: list[str]) -> list[str]:
    rows: list[str] = []
    buffer = ""

    for raw_line in block_lines:
        stripped = raw_line.strip()
        if not buffer and not stripped.startswith("||"):
            continue

        if buffer:
            buffer += "\n" + stripped
        else:
            buffer = stripped

        if stripped.endswith("||"):
            rows.append(buffer)
            buffer = ""

    return rows


def parse_formula_ingredients_from_block(block_lines: list[str]) -> set[str]:
    rows = split_table_rows(block_lines)
    ingredients: set[str] = set()

    for row in rows:
        cells = [cell.strip() for cell in row.split("||") if cell.strip()]
        if len(cells) < 2:
            continue

        label_match = re.search(r"'''([^']+?)'''", cells[0])
        if label_match:
            label = clean_markup(label_match.group(1))
        else:
            label = clean_markup(cells[0])

        if label != "조합식":
            continue

        value_raw = " || ".join(cells[1:])
        for target, display in LINK_PATTERN.findall(value_raw):
            if target.startswith("파일:"):
                continue
            name = clean_display_name(display)
            if name:
                ingredients.add(name)

    return ingredients


def parse_detail_blocks(lines: list[str]) -> dict[str, dict[str, object]]:
    blocks: dict[str, dict[str, object]] = {}
    current_name = None
    current_lines: list[str] = []

    for line in lines:
        anchor_match = ANCHOR_PATTERN.match(line.strip())
        if anchor_match:
            if current_name is not None:
                fields = parse_fields_from_block(current_lines)
                if fields and current_name not in blocks:
                    blocks[current_name] = {
                        "fields": fields,
                        "raw_block": "\n".join(current_lines),
                        "formula_ingredients": parse_formula_ingredients_from_block(current_lines),
                    }
            current_name = clean_markup(anchor_match.group(1))
            current_lines = []
            continue

        if current_name is None:
            continue

        if line.strip() == "----":
            fields = parse_fields_from_block(current_lines)
            if fields and current_name not in blocks:
                blocks[current_name] = {
                    "fields": fields,
                    "raw_block": "\n".join(current_lines),
                    "formula_ingredients": parse_formula_ingredients_from_block(current_lines),
                }
            current_name = None
            current_lines = []
            continue

        current_lines.append(line)

    if current_name is not None:
        fields = parse_fields_from_block(current_lines)
        if fields and current_name not in blocks:
            blocks[current_name] = {
                "fields": fields,
                "raw_block": "\n".join(current_lines),
                "formula_ingredients": parse_formula_ingredients_from_block(current_lines),
            }

    return blocks


def derive_synthesis_obtainable(field_pairs: list[tuple[str, str]], raw_block: str) -> str:
    has_formula = any(label == "조합식" for label, _ in field_pairs)
    if has_formula:
        return "예"

    return "아니오"


def derive_used_as_material(raw_block: str) -> str:
    # Keep this conservative: mark "예" only when the block explicitly says
    # the gift is used as material, otherwise classify as "아니오".
    if any(token in raw_block for token in ["합성 재료", "재료로 사용", "조합 재료"]):
        return "예"
    return "아니오"


def derive_pack_difficulty(raw_block: str) -> str:
    levels: list[str] = []
    if "익스트림 난이도" in raw_block:
        levels.append("익스트림")
    if "하드 난이도" in raw_block:
        levels.append("하드")
    if not levels:
        levels.append("일반")
    return ", ".join(levels)


def derive_limited_pack(raw_block: str) -> str:
    if "한정" not in raw_block and "테마팩" not in raw_block:
        return "없음"

    # Extract quoted pack names only near "한정" expressions to avoid template/style noise.
    segments = [m.group(0) for m in re.finditer(r"[^\n]{0,140}한정[^\n]{0,140}", raw_block)]
    quoted: list[str] = []
    for seg in segments:
        quoted.extend([m.group(1).strip() for m in re.finditer(r"'([^']+)'", seg)])

    banned = {
        "하드 난이도",
        "익스트림 난이도",
        "합성 기프트",
        "기프트 상세 정보",
        "화상",
        "출혈",
        "진동",
        "파열",
        "침잠",
        "호흡",
        "충전",
        "참격",
        "관통",
        "타격",
        "범용",
    }

    def is_valid_pack_name(name: str) -> bool:
        if not name or name in banned:
            return False
        if re.fullmatch(r"\d+", name):
            return False
        if len(name) < 3:
            return False
        if len(name) > 40:
            return False
        if any(token in name for token in ["난이도", "기프트", "코스트", "기프트 상세"]):
            return False
        if not re.search(r"[가-힣]", name):
            return False
        # Keep human-readable Korean/ASCII names with common separators.
        return bool(re.match(r"^[0-9A-Za-z가-힣\s\-:&,.!]+$", name))

    seen: set[str] = set()
    filtered: list[str] = []
    for name in quoted:
        if not is_valid_pack_name(name):
            continue
        if name in seen:
            continue
        seen.add(name)
        filtered.append(name)

    if filtered:
        return ", ".join(filtered)

    # If related content is not clearly stated with identifiable pack names,
    # classify as "없음".
    return "없음"


def parse_effect_items(value: str) -> list[tuple[str, str]]:
    def normalize_effect_label(label: str) -> str:
        raw = label.strip()
        if raw == "++":
            return "2강화"
        if raw == "+":
            return "1강화"
        if raw in {"기본 효과", "기본"}:
            return "기본 효과"
        return raw

    items: list[tuple[str, str]] = []
    chunks = re.findall(r"\*\s*([^*]+?)(?=(?:\s\*\s)|$)", value)
    if not chunks:
        plain = value.strip()
        if plain:
            items.append(("기본 효과", plain))
        return items

    for chunk in chunks:
        text = re.sub(r"\s+", " ", chunk).strip()
        if not text:
            continue

        if " / " in text:
            head, body = text.split(" / ", 1)
            head = normalize_effect_label(head.strip().rstrip(":"))
            body = body.strip()
            if head and body:
                items.append((head, body))
                continue

        items.append(("기본 효과", text))

    return items


def parse_language_items(value: str) -> list[tuple[str, str]]:
    parts = [p.strip() for p in value.split(" / ") if p.strip()]
    labels = ["한국어", "영어", "일본어"]
    items: list[tuple[str, str]] = []

    for idx, part in enumerate(parts):
        if idx < len(labels):
            label = labels[idx]
        else:
            label = f"기타 {idx - len(labels) + 1}"
        items.append((label, part))

    return items


def refine(input_path: Path, title: str) -> str:
    lines = input_path.read_text(encoding="utf-8").splitlines()
    list_mapping = parse_list_mapping(lines)
    detail_mapping = parse_detail_blocks(lines)
    all_names = sorted(detail_mapping.keys())

    out_lines = [f"# {title}", ""]
    for name in all_names:
        list_info = list_mapping.get(name, {})
        meta = detail_mapping.get(name, {})
        field_pairs = list(meta.get("fields", []))
        raw_block = str(meta.get("raw_block", ""))

        has_grade = any(label == "등급" for label, _ in field_pairs)
        if not has_grade and "grade" in list_info:
            field_pairs.insert(0, ("등급", str(list_info["grade"])))

        if "category" in list_info and not any(label == "분류" for label, _ in field_pairs):
            field_pairs.append(("분류", str(list_info["category"])))

        used_as_material = derive_used_as_material(raw_block)
        synth_obtainable = derive_synthesis_obtainable(field_pairs, raw_block)
        pack_difficulty = derive_pack_difficulty(raw_block)
        limited_pack = derive_limited_pack(raw_block)

        out_lines.append(f"## {name}")
        written_core = False

        for label, value in field_pairs:
            if label == "등급":
                out_lines.append(f"- {label}: {value}")
                written_core = True
                break

        if not written_core and "grade" in list_info:
            out_lines.append(f"- 등급: {list_info['grade']}")

        for label, value in field_pairs:
            if label == "분류":
                out_lines.append(f"- {label}: {value}")
                break

        out_lines.append(f"- 합성 재료 사용 여부: {used_as_material}")
        out_lines.append(f"- 합성 획득 여부: {synth_obtainable}")
        out_lines.append(f"- 획득 카드팩 난이도: {pack_difficulty}")
        out_lines.append(f"- 획득 한정 카드팩: {limited_pack}")

        for label, value in field_pairs:
            if label in {"등급", "분류"}:
                continue
            if label == "효과":
                out_lines.append("- 효과:")
                for item_label, item_value in parse_effect_items(value):
                    out_lines.append(f"  - {item_label}: {item_value}")
                continue

            if label == "언어별 표기":
                out_lines.append("- 언어별 표기:")
                for lang_label, lang_value in parse_language_items(value):
                    out_lines.append(f"  - {lang_label}: {lang_value}")
                continue

            out_lines.append(f"- {label}: {value}")
        out_lines.append("")

    return "\n".join(out_lines).rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Refine wiki raw gift data into deterministic markdown.",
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
        help="Markdown H1 title for the refined output.",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    content = refine(input_path=input_path, title=args.title)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
