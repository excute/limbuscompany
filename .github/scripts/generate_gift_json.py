#!/usr/bin/env python3
"""Generate gift JSON files from refined markdown data.

Reads data/refined/gift-*.md and produces data/json/gift-*.json.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT_GLOB = "gift-*.md"
REFINED_DIR = ROOT / "data/refined"
JSON_DIR = ROOT / "data/json"

# ── Enum definitions (must stay in sync with json.instructions.md) ──────────

CONDITION_ENUM: list[str] = [
    "충전 5인",
    "파열 5인",
    "침잠 5인",
    "진동 5인",
    "출혈 5인",
    "호흡 5인",
    "화상 5인",
    "완전 공명",
    "공명",
    "웨이브 첫 턴",
    "턴 시작",
    "턴 종료",
    "전투 시작",
    "적중",
    "합 승리",
    "치명타 적중",
    "흐트러짐",
    "E.G.O 사용",
]

EFFECT_ENUM: list[str] = [
    "피해량 증가",
    "최종 위력 증가",
    "합 위력 증가",
    "충전 역장 추가",
    "충전 위력 획득",
    "파열 위력 부여",
    "파열 횟수 부여",
    "침잠 위력 부여",
    "침잠 횟수 부여",
    "진동 위력 부여",
    "진동 횟수 부여",
    "출혈 위력 부여",
    "출혈 횟수 부여",
    "호흡 위력 획득",
    "호흡 횟수 증가",
    "화상 위력 부여",
    "공격 레벨 감소 부여",
    "방어 레벨 감소 부여",
    "취약 부여",
    "정신력 회복",
    "정신력 감소",
    "흐트러짐 구간 추가",
]

# Extra search patterns for enum values that may appear in paraphrased form.
# Each entry maps (enum_value) -> list of additional patterns to search for.
CONDITION_ALIASES: dict[str, list[str]] = {
    "충전 5인": ["충전 횟수 또는 특수 충전", "충전 스킬을 보유한 인격이 5인"],
    "파열 5인": ["파열 위력 또는 파열 횟수를 부여하는", "파열 스킬을 보유한 인격이 5인"],
    "침잠 5인": ["침잠 위력 또는 특수 침잠", "침잠 스킬을 보유한 인격이 5인"],
    "진동 5인": ["진동 위력 또는 진동 횟수를 부여하는", "진동 스킬을 보유한 인격이 5인"],
    "출혈 5인": ["출혈 위력 또는 출혈 횟수를 부여하는", "출혈 스킬을 보유한 인격이 5인"],
    "호흡 5인": ["호흡 횟수 또는 특수 호흡", "호흡 스킬을 보유한 인격이 5인"],
    "화상 5인": ["화상 위력 또는 화상 횟수를 부여하는", "화상 스킬을 보유한 인격이 5인"],
    # 공명 must not false-match on 완전 공명 — restrict to non-full resonance context
    "공명": ["공명을 발동", "공명 발동"],
}

EFFECT_ALIASES: dict[str, list[str]] = {
    "충전 역장 추가": ["충전 역장"],
    "충전 위력 획득": ["충전 위력"],
    "파열 위력 부여": ["파열 위력"],
    "파열 횟수 부여": ["파열 횟수"],
    "침잠 위력 부여": ["침잠 위력"],
    "침잠 횟수 부여": ["침잠 횟수"],
    "진동 위력 부여": ["진동 위력"],
    "진동 횟수 부여": ["진동 횟수"],
    "출혈 위력 부여": ["출혈 위력"],
    "출혈 횟수 부여": ["출혈 횟수"],
    "화상 위력 부여": ["화상 위력"],
    "호흡 위력 획득": ["호흡 위력"],
    "호흡 횟수 증가": ["호흡 횟수"],
    "공격 레벨 감소 부여": ["공격 레벨 감소"],
    "방어 레벨 감소 부여": ["방어 레벨 감소"],
    "취약 부여": ["취약"],
}

# Classify each condition into ally or opponent side.
# Ally conditions: player-team state triggers.
# Opponent conditions: enemy state triggers.
OPPONENT_CONDITIONS: frozenset[str] = frozenset({"흐트러짐"})

# Classify each effect into ally or opponent side.
# Opponent effects: debuffs/ailments applied to enemies, fields placed on enemy side.
# Ally effects: buffs/resources gained by the player team.
OPPONENT_EFFECTS: frozenset[str] = frozenset(
    {
        "충전 역장 추가",
        "파열 위력 부여",
        "파열 횟수 부여",
        "침잠 위력 부여",
        "침잠 횟수 부여",
        "진동 위력 부여",
        "진동 횟수 부여",
        "출혈 위력 부여",
        "출혈 횟수 부여",
        "화상 위력 부여",
        "공격 레벨 감소 부여",
        "방어 레벨 감소 부여",
        "취약 부여",
        "정신력 감소",
        "흐트러짐 구간 추가",
    }
)


# ── Parsing helpers ─────────────────────────────────────────────────────────

def parse_refined_file(path: Path) -> tuple[str, list[dict]]:
    """Parse a refined gift markdown file.

    Returns (list_title, list_of_gift_dicts).
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    title = ""
    gifts: list[dict] = []
    current: dict | None = None
    current_nested_field: str | None = None

    for line in lines:
        # H1 → list title
        if line.startswith("# ") and not line.startswith("## "):
            title = line[2:].strip()
            continue

        # H2 → new gift block
        if line.startswith("## "):
            if current is not None:
                gifts.append(current)
            current = {"_name": line[3:].strip(), "_fields": {}, "_effect_items": [], "_lang_items": []}
            current_nested_field = None
            continue

        if current is None:
            continue

        # Nested bullet under 효과 or 언어별 표기
        if line.startswith("  - "):
            nested_val = line[4:].strip()
            if current_nested_field == "효과":
                current["_effect_items"].append(nested_val)
            elif current_nested_field == "언어별 표기":
                current["_lang_items"].append(nested_val)
            continue

        # Top-level bullet
        if line.startswith("- "):
            content = line[2:].strip()
            if ": " in content:
                key, _, val = content.partition(": ")
                key = key.strip()
                val = val.strip()
                if key == "효과":
                    current_nested_field = "효과"
                elif key == "언어별 표기":
                    current_nested_field = "언어별 표기"
                else:
                    current_nested_field = None
                    current["_fields"][key] = val
            elif content.endswith(":"):
                # Field with nested list (e.g. "효과:" or "언어별 표기:")
                key = content[:-1].strip()
                if key == "효과":
                    current_nested_field = "효과"
                elif key == "언어별 표기":
                    current_nested_field = "언어별 표기"
                else:
                    current_nested_field = None
            else:
                current_nested_field = None
                current["_fields"][content] = ""
            continue

        # Non-bullet, non-heading line resets nested context
        if not line.strip():
            current_nested_field = None

    if current is not None:
        gifts.append(current)

    return title, gifts


def extract_conditions_and_effects(
    effect_items: list[str],
) -> tuple[list[str], list[str], list[str], list[str]]:
    """Extract conditions and effects from 효과 bullet items.

    Returns (ally_conditions, opponent_conditions, ally_effects, opponent_effects).
    """
    # Collect full text from all effect variants
    full_text = " ".join(effect_items)

    # For detecting 공명 (partial resonance) we need text that excludes 완전 공명
    text_without_full_resonance = full_text.replace("완전 공명", "")

    ally_conditions: list[str] = []
    opp_conditions: list[str] = []
    ally_effects: list[str] = []
    opp_effects: list[str] = []

    seen: set[str] = set()

    for cond in CONDITION_ENUM:
        if cond in seen:
            continue
        # For 공명, search in text with 완전 공명 removed to avoid false positives
        search_text = text_without_full_resonance if cond == "공명" else full_text
        aliases = CONDITION_ALIASES.get(cond, [])
        patterns = [cond] + aliases
        if any(p in search_text for p in patterns):
            seen.add(cond)
            if cond in OPPONENT_CONDITIONS:
                opp_conditions.append(cond)
            else:
                ally_conditions.append(cond)

    seen_effects: set[str] = set()
    for eff in EFFECT_ENUM:
        if eff in seen_effects:
            continue
        patterns = [eff] + EFFECT_ALIASES.get(eff, [])
        if any(p in full_text for p in patterns):
            seen_effects.add(eff)
            if eff in OPPONENT_EFFECTS:
                opp_effects.append(eff)
            else:
                ally_effects.append(eff)

    return ally_conditions, opp_conditions, ally_effects, opp_effects


def build_tags(fields: dict[str, str]) -> list[str]:
    """Build tags array from metadata fields."""
    tags: list[str] = []

    if fields.get("합성 재료 사용 여부") == "예":
        tags.append("합성 재료")
    if fields.get("합성 획득 여부") == "예":
        tags.append("합성 획득")

    difficulty = fields.get("획득 카드팩 난이도", "")
    for level in ["일반", "하드", "익스트림"]:
        if level in difficulty:
            tags.append(f"획득 카드팩: {level}")

    limited = fields.get("획득 한정 카드팩", "")
    if limited and limited not in {"없음", "알 수 없음"}:
        for pack in [p.strip() for p in limited.split(",") if p.strip()]:
            tags.append(f"획득 한정 카드팩: {pack}")

    return tags


def build_gift_item(raw: dict) -> dict:
    name = raw["_name"]
    fields = raw["_fields"]
    effect_items = raw["_effect_items"]

    grade_str = fields.get("등급", "0")
    try:
        grade = int(grade_str)
    except ValueError:
        grade = 0

    category = fields.get("분류", "")

    event_raw = fields.get("연관", "")
    event = [e.strip() for e in event_raw.split(" / ") if e.strip()] if event_raw else []

    tags = build_tags(fields)

    ally_cond, opp_cond, ally_eff, opp_eff = extract_conditions_and_effects(effect_items)

    return {
        "name": name,
        "grade": grade,
        "category": category,
        "event": event,
        "tags": tags,
        "ally_conditions": ally_cond,
        "opponent_conditions": opp_cond,
        "ally_effects": ally_eff,
        "opponent_effects": opp_eff,
    }


def convert_file(input_path: Path, output_path: Path) -> None:
    _, gifts_raw = parse_refined_file(input_path)
    items = [build_gift_item(g) for g in gifts_raw]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(items, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Written: {output_path} ({len(items)} gifts)")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate gift JSON files from refined markdown.",
    )
    parser.add_argument(
        "--input",
        default=None,
        help="Path to a specific refined markdown file. Defaults to all gift-*.md in data/refined/.",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output JSON file path. Required when --input is specified.",
    )
    args = parser.parse_args()

    if args.input:
        input_path = Path(args.input)
        if args.output:
            output_path = Path(args.output)
        else:
            output_path = JSON_DIR / (input_path.stem + ".json")
        convert_file(input_path, output_path)
    else:
        for md_file in sorted(REFINED_DIR.glob(DEFAULT_INPUT_GLOB)):
            json_file = JSON_DIR / (md_file.stem + ".json")
            convert_file(md_file, json_file)


if __name__ == "__main__":
    main()
