---
applyTo: "data/refined/dungeon-*.md"
---

# Dungeon Refine Instructions (raw -> refined)

- Input: `data/raw/dungeon-*.txt` files in this repository
- Goal: Extract only theme card pack names and appearance floors from the main dungeon theme card pack table

## 1. Pipeline Rule (Mandatory)

Follow this order every time:

1. raw source update (`data/raw`)
2. refine output update (`data/refined`)
3. JSON update (`data/json`)

Never skip step 2 when source changed.

## 2. Input and Output Mapping

Use one refined file per raw file with a deterministic naming rule.

- Input pattern: `data/raw/dungeon-*.txt`
- Output pattern: `data/refined/dungeon-*.md`
- Mapping rule: keep the raw basename and change `.txt` to `.md`.

Example:

- `data/raw/dungeon-7-r152.txt` -> `data/refined/dungeon-7-r152.md`

Do not hardcode specific revision suffixes or expected file counts.

## 3. Refine Target Data

Extract data only from the main table titled `이름과 거미의 거울 테마 카드팩 목록`.

For each actual card pack row, preserve only:

- 카드팩 이름
- 일반 출현 층
- 하드 출현 층

Ignore all other columns and all surrounding prose.

## 4. Scope Rules

Include:

- every real card pack row inside the main theme card pack table
- rows under subsection separators such as 이야기 테마, 공격 유형 테마, 죄악 속성 테마, 키워드 테마

Exclude:

- the table title row
- the column header row
- group separator rows with no card pack data
- the `히든 카드팩` table
- the `평행중첩 EXTREME 모드 전용 테마 카드팩 목록` table

## 5. Sanitization Rules (Deterministic)

Apply rules in the same order for all files.

1. Strip wiki formatting from card pack names.

- Remove wrappers such as `{{{...}}}`, color tags, bold markup, image markup, and link markup.
- Keep the visible Korean name text only.

1. Read appearance floors from the two appearance columns.

- `Normal[br]출현` -> `일반 출현 층`
- `Hard[br]출현` -> `하드 출현 층`

1. Normalize missing appearance values.

- Convert `-` or an empty cell to `없음`.

1. Normalize text values.

- trim leading and trailing spaces
- collapse repeated internal spaces to a single space
- preserve commas and `층` suffixes as written

1. Preserve source order.

- Do not sort entries alphabetically.
- Keep rows in the same order as the source table.

## 6. Refined File Format

Each refined file must be UTF-8 plain text with this format:

```markdown
# <Table Title>

## <Card Pack Name>
- 일반 출현 층: <값>
- 하드 출현 층: <값>
```

Example:

```markdown
# 이름과 거미의 거울 테마 카드팩 목록

## 잊혀진 자들
- 일반 출현 층: 1층
- 하드 출현 층: 1층
```

Do not include table markup, TSV, extra metadata headers, or any raw wiki markup.

## 7. Validation Checklist

Before finishing refine output:

1. Confirm the file starts with exactly one H1 title.
2. Confirm each included card pack is represented by one H2 heading.
3. Confirm each card pack has exactly two bullet fields: `일반 출현 층`, `하드 출현 층`.
4. Confirm no hidden or extreme-only table rows are included.
5. Confirm no raw wiki markup remains in names or values.
6. Confirm source order is preserved.

## 8. Change Policy

When dungeon refining rules need changes:

1. update this instructions file first
2. explain why the rule changed
3. regenerate affected refined files consistently
