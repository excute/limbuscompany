---
applyTo: "data/json/*.json"
---

# JSON Instructions (refined -> json)

- Input: `data/refined/gift-*.md`
- Output: `data/json/*.json`
- Goal: Convert refined markdown into deterministic JSON for web client use

## 1. Pipeline Rule (Mandatory)

Always follow this order:

1. raw source update (`data/raw`)
2. refined update (`data/refined`)
3. JSON update (`data/json`)

Never update JSON directly from raw text.

## 2. File Mapping Rule

- Input pattern: `data/refined/gift-*.md`
- Output pattern: `data/json/*.json`
- Mapping rule: keep same basename, change extension from `.md` to `.json`

Examples:

- `data/refined/gift-basic-7-keywords-r60.md` -> `data/json/gift-basic-7-keywords-r60.json`
- `data/refined/gift-other-keywords-r86.md` -> `data/json/gift-other-keywords-r86.json`

## 3. JSON Top-level Schema

Top-level JSON must be an array of gift objects.

```json
[{
 "name": "1B 타입 팔각 볼트",
 "grade": 2,
 "category": "충전",
 "event": ["환상체: 당신은 강해졌나요"],
 "tags": ["합성 획득", "획득 카드팩: 일반"],
 "ally_conditions": ["충전 5인", "턴 시작", "턴 종료"],
 "opponent_conditions": [],
 "ally_effects": ["피해량 증가", "충전 위력 획득"],
 "opponent_effects": ["충전 역장 추가"]
}]
```

Rules:

- Do not include metadata fields such as `version`, `last_updated`, `source_refined`, `list_title`.
- One file contains only gift records.

## 4. Gift Item Schema

Each `## <Gift Name>` block becomes one item.

Required keys:

- `name`: primary key, string
- `grade`: number
- `category`: string (enum)
- `event`: array of string
- `tags`: array of string (enum)
- `ally_conditions`: array of string (enum)
- `opponent_conditions`: array of string (enum)
- `ally_effects`: array of string (enum)
- `opponent_effects`: array of string (enum)

Rules:

- `name` must be unique in the same file.
- `grade` must be numeric.
- `event` comes from `연관` and can contain multiple values.
- `tags` comes from top metadata fields in refined files.
- `ally_conditions`, `opponent_conditions`, `ally_effects`, `opponent_effects` are compact tag arrays extracted from `효과` text.

## 5. Field Mapping Rule

- `name` <- H2 title text (`## ...`)
- `grade` <- `- 등급`
- `category` <- `- 분류`
- `event` <- `- 연관`
  - split by ` / ` when multiple relations are written in one line
  - preserve each element as plain string
- `tags` <- metadata fields from the top of each refined gift block
  - `- 합성 재료 사용 여부: 예` -> `합성 재료`
  - `- 합성 획득 여부: 예` -> `합성 획득`
  - `- 획득 카드팩 난이도: 일반|하드|익스트림` -> `획득 카드팩: 일반|하드|익스트림`
  - `- 획득 한정 카드팩: <value>` -> `획득 한정 카드팩: <value>`
  - omit tags whose source value is `아니오` or `없음`
- `ally_conditions` <- conditions applied to self/allies side from `효과`
- `opponent_conditions` <- conditions about opponent/enemy state from `효과`
- `ally_effects` <- effects that apply to self/allies side from `효과`
- `opponent_effects` <- effects that apply to opponent/enemy side from `효과`

## 6. Enum Definitions (Draft v1)

### 6.1 category enum

Allowed values:

- `충전`
- `파열`
- `침잠`
- `진동`
- `출혈`
- `호흡`
- `화상`
- `관통`
- `참격`
- `타격`
- `범용`

### 6.2 tags enum (shared)

Allowed values (first draft):

- `합성 재료`
- `합성 획득`
- `획득 카드팩: 일반`
- `획득 카드팩: 하드`
- `획득 카드팩: 익스트림`

Special form:

- `획득 한정 카드팩: <value>` is a free-form tag prefix, not a closed enum entry.
- If the field contains multiple comma-separated values, split them into separate tags with the same prefix.

### 6.3 condition enum (shared)

Allowed values (first draft):

- `충전 5인`
- `파열 5인`
- `침잠 5인`
- `진동 5인`
- `출혈 5인`
- `호흡 5인`
- `화상 5인`
- `완전 공명`
- `공명`
- `웨이브 첫 턴`
- `턴 시작`
- `턴 종료`
- `전투 시작`
- `적중`
- `합 승리`
- `치명타 적중`
- `흐트러짐`
- `E.G.O 사용`

Used in both fields:

- `ally_conditions`
- `opponent_conditions`

### 6.4 effects enum (shared)

Allowed values (first draft):

- `피해량 증가`
- `최종 위력 증가`
- `합 위력 증가`
- `충전 역장 추가`
- `충전 위력 획득`
- `파열 위력 부여`
- `파열 횟수 부여`
- `침잠 위력 부여`
- `침잠 횟수 부여`
- `진동 위력 부여`
- `진동 횟수 부여`
- `출혈 위력 부여`
- `출혈 횟수 부여`
- `호흡 위력 획득`
- `호흡 횟수 증가`
- `화상 위력 부여`
- `공격 레벨 감소 부여`
- `방어 레벨 감소 부여`
- `취약 부여`
- `정신력 회복`
- `정신력 감소`
- `흐트러짐 구간 추가`

Used in both fields:

- `ally_effects`
- `opponent_effects`

## 7. Data Quality Rule

- Convert `등급` to number
- Keep original wording in `event` values
- Keep `tags` deterministic and derived only from top metadata fields
- Keep split condition/effect arrays concise and deterministic
- Keep array item order deterministic by effect flow in source text (left-to-right, sentence order)
- Do not insert unknown placeholders (for example `불명`)
- Do not include wiki markup remnants

## 8. Validation Checklist

Before finishing:

1. JSON parse succeeds.
2. Every item has `name`, `grade`, `category`, `event`, `tags`, `ally_conditions`, `opponent_conditions`, `ally_effects`, `opponent_effects`.
3. `grade` is numeric.
4. `category` values are inside enum.
5. `tags` values are inside shared tags enum or the allowed free-form limited-pack prefix form.
6. `ally_conditions` and `opponent_conditions` values are inside shared condition enum.
7. `ally_effects` and `opponent_effects` values are inside shared effects enum.
8. `name` is unique in the file.

## 9. Change Policy

When schema rules change:

1. update this instructions file first
2. explain why schema changed
3. regenerate affected `data/json/*.json` consistently
