---
applyTo: "data/refined/gift-*.md"
---

# Refine Instructions (raw -> refined)

- Input: `data/raw/gift-*.txt` files in this repository
- Goal: Convert NamuWiki raw text into deterministic refined text for JSON generation

## 1. Pipeline Rule (Mandatory)

Follow this order every time:

1. raw source update (`data/raw`)
2. refine output update (`data/refined`)
3. JSON update (`data/json`)

Never skip step 2 when source changed.

## 2. Input and Output Mapping

Use one refined file per raw file with a deterministic naming rule.

- Input pattern: `data/raw/gift-*.txt`
- Output pattern: `data/refined/gift-*.md`
- Mapping rule: keep the raw basename and change `.txt` to `.md`.

Examples:

- `data/raw/gift-basic-7-keywords-r60.txt` -> `data/refined/gift-basic-7-keywords-r60.md`
- `data/raw/gift-other-keywords-r86.txt` -> `data/refined/gift-other-keywords-r86.md`
- `data/raw/gift-themed-r283.txt` -> `data/refined/gift-themed-r283.md`

Do not hardcode specific revision suffixes (for example `r60`, `r86`, `r283`) or expected file counts.

This instructions file applies only to gift-derived refined outputs. Dungeon-derived refined outputs must use the dedicated dungeon instructions file.

## 3. Refine Target Data

This refine stage must preserve each gift's structured detail fields from the source detail table.

- list title (H1)
- gift name (H2 per gift)
- gift attributes as bullet lines under each gift
  - required: 등급
  - required: keep every original detail-table field label/value pair found for that gift
  - allowed extra stable field: 분류 (from the keyword list section)
  - required derived fields (must be added for every gift):
    - `합성 재료 사용 여부`: `예` | `아니오` | `알 수 없음`
    - `합성 획득 여부`: `예` | `아니오` | `알 수 없음`
    - `획득 카드팩 난이도`: `일반` | `하드` | `익스트림` | 복수값(`일반, 하드` 등) | `알 수 없음`
    - `획득 한정 카드팩`: 카드팩 이름 목록(콤마 구분) | `없음` | `알 수 없음`

Do not preserve long prose paragraphs outside the detail table.

## 4. Sanitization Rules (Deterministic)

Apply rules in the same order for all files.

1. Remove non-data wiki directives and layout lines:

- lines starting with `[[분류:`
- lines starting with `[include(`
- lines exactly `[목차]` or `[clearfix]`
- lines starting with `##@`
- lines containing only style/template control blocks (`{{{#!style`, `{{{#!if`, matching closing braces)

1. Build gift identity and category mapping from the list section.

- Primary link pattern: `[[...#anchor|display]]`
- If display contains formatting wrappers (example `'''{{{#900 NAME}}}'''`), strip wrappers and keep plain display text.
- Keep Korean punctuation and spaces as-is in the final display text.

1. Extract gift fields from the per-gift detail section (`[anchor(...)]` blocks).

- Parse rows in the gift detail table and preserve all field label/value pairs.
- Examples of labels to preserve when present: `연관`, `등급`, `조합식`, `첫 등장`, `강화 여부`, `효과`, `언어별 표기`.
- Do not include decorative/layout rows that are not semantic field labels (for example icon/title/style rows).
- Do not include unknown placeholder values such as `불명`.
- If a gift has no detail anchor block in the current raw file, omit that gift from refined output (do not emit partial entries with only `등급`/`분류`).
- Preserve field order as it appears in the source block.
- Strip wiki markup in values (`[[...]]`, `{{{...}}}`, `'''...'''`, `include(...)`, HTML/style tags), keeping readable plain text.

1. Derive synthesis/pack metadata for each gift.

- `합성 획득 여부`:
  - `조합식` 필드가 존재하면 `예`.
  - 그 외에는 `아니오`로 분류한다.
- `합성 재료 사용 여부`:
  - 현재 기프트의 상세 블록 안에 재료 사용이 명시된 경우에만 `예`.
  - 그 외에는 `아니오`로 분류한다.
- `획득 카드팩 난이도`:
  - 원문 내 명시(`하드 난이도 한정`, `익스트림 난이도 한정` 등)와 `첫 등장`/획득 조건 문구를 근거로 결정.
  - 복수 난이도 가능 시 콤마로 병기.
  - 판단 근거가 부족하면 `알 수 없음`.
- `획득 한정 카드팩`:
  - 원문 내 `'<카드팩명>' 한정`, `테마팩` 관련 명시에서 카드팩명을 추출.
  - 한정 정보가 명시적으로 없으면 `없음`.
  - 카드팩명이 불명확하거나 관련 내용이 기재되어 있지 않으면 `없음`.

1. Unknown handling (mandatory):

- 기존 필드의 원문 값 `불명`은 유지하지 않는다.
- 파생 필드는 본 문서의 보수적 기본값 규칙(`아니오` 또는 `없음`)을 따른다.

1. Normalize text values:

- trim leading/trailing spaces
- collapse internal repeated spaces to a single space
- keep original letter case

1. De-duplicate by gift name within the same refined file.

- if the same gift appears multiple times, keep a single entry

1. Sort entries deterministically:

- by gift name ascending (Korean lexical order)

## 5. Refined File Format

Each refined file must be UTF-8 plain text with this format:

1. one markdown H1 title for the list
2. repeated gift blocks

Required markdown structure:

```markdown
# <List Title>

## <Gift Name>
- 등급: <number>
- 분류: <keyword>
- 합성 재료 사용 여부: <예|아니오|알 수 없음>
- 합성 획득 여부: <예|아니오|알 수 없음>
- 획득 카드팩 난이도: <값>
- 획득 한정 카드팩: <값>
- <Original Field Name>: <value>

For list-like fields, use nested markdown lists:

- `효과` must be rendered as a parent bullet with child bullets per effect item.
- If no explicit effect variant label exists, use `기본 효과` as the child label.
- Do not use non-semantic placeholder labels such as `항목`.
- Normalize effect variant labels:
  - `기본 효과` -> `기본 효과`
  - `+` -> `1강화`
  - `++` -> `2강화`
- `언어별 표기` must be rendered as a parent bullet with child bullets for each language.
- In `언어별 표기`, include explicit language labels in this order when present:
  - `한국어`
  - `영어`
  - `일본어`
- If additional language values exist beyond the three standard labels, keep them as `기타 1`, `기타 2`, ... in order.

## <Gift Name>
- 등급: <number>
```

For this repository, keep labels in Korean by default:

- H1 example: `# 기본 7 키워드 기프트 목록`
- gift heading example: `## 불꽃의 편린`
- required bullet example: `- 등급: 4`
- stable field example: `- 분류: 화상`
- derived field example: `- 합성 획득 여부: 예`
- additional bullets: preserve original field labels from the source document without renaming
- nested list example:

```markdown
- 효과:
  - 기본 효과: ...
  - 1강화: ...
  - 2강화: ...
- 언어별 표기:
  - 한국어: 불꽃의 편린
  - 영어: Glimpse of Flames
  - 일본어: 炎の片鱗
```

Do not include TSV rows, metadata header lines, or raw wiki markup.

## 6. Validation Checklist

Before finishing refine output:

1. Confirm file is valid UTF-8 text.
2. Confirm the file starts with exactly one H1 list title.
3. Confirm each gift is represented by one H2 heading.
4. Confirm each gift block includes `- 등급: <number>`.
5. Confirm no wiki markup remains in gift names or field values.
6. Confirm duplicate gift names are removed.
7. Confirm original source detail-table field labels are preserved without omission or renaming.
8. Confirm deterministic sorting is applied.
9. Confirm all gifts include the 4 derived metadata fields.
10. If any of the 4 derived fields are `알 수 없음`, report those gifts explicitly in the task summary.

## 7. Copyright and Minimization Rule

- Keep only minimal data needed for feature rendering.
- Avoid storing long original narrative text in refined output.
- If source traceability is needed, keep it outside gift blocks (for example in commit message or separate notes), not as TSV metadata lines.

## 8. Change Policy

When refining rules need changes:

1. update this instructions file first
2. explain why the rule changed
3. regenerate affected refined files consistently
