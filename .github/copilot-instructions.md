# Copilot Instructions for This Repository

## 1) Project Purpose

This repository aims to build a GitHub Pages-based static website that helps users quickly understand key information about Limbus Company at a glance.

Core constraints:

- Do not implement a server application.
- The site must work with client-side scripts and JSON data only.
- Data updates are recurring tasks and must follow the defined pipeline.

## 2) Default Work Modes

Work in this repository is divided into two modes.

### A. Data Update Mode (Recurring)

Use this mode whenever game information is added or updated.

1. The user collects required information from NamuWiki source text and stores it in the repository.
2. The agent sanitizes and filters the source into separate refined artifacts.
3. The agent reads refined artifacts and generates or updates JSON for the website.

### B. Web Feature/UI Mode (Occasional)

Use this mode only when initial implementation or UI/feature changes are needed.

- Proceed through user-agent Q&A.
- Prioritize readability and fast information discovery.

## 3) Mandatory Agent Rules

1. Always follow the data pipeline order:
   source (raw) -> refined -> JSON.
2. If source text changes, never skip the sanitize step.
3. Never mix source data and refined data in one file.
4. Do not introduce server-dependent features.
5. Keep outputs as deterministic as possible:
   the same input should produce the same refined output and the same JSON.
6. Minimize destructive edits:
   modify only impacted files and keep diffs small.
7. Avoid bash and script execution during agent operation.
8. If a one-off script is needed, save it under `.github/scripts/` first and run that saved file instead of an ad-hoc heredoc or inline script.

## 4) Recommended Repository Structure

Unless the user requests otherwise, use the following structure by default.

```text
.
|- data/
|  |- raw/               # User-provided source text (input only)
|  |- refined/           # Sanitized/filtered results
|  |- json/              # Final data consumed by UI
|- scripts/              # Data transformation utilities (optional)
|- web/ or docs/         # GitHub Pages static assets
`- README.md
```

If this structure does not exist yet, explicitly create folders and keep naming consistent.

## 5) Data Processing Standards

When handling wiki source text:

1. Remove unnecessary wiki markup/formatting for the site.
2. Normalize whitespace and line breaks.
3. Keep only fields required by the UI.
4. Convert ambiguous labels into stable keys.
5. Preserve source metadata when possible (for example: document name, collection/update date).

When generating JSON:

1. Use stable IDs and key names.
2. Keep schema consistent across files.
3. Apply predictable sorting where order has no semantic meaning.
4. Validate JSON parseability.
5. Use UTF-8 encoding and do not include comments.

## 6) Recommended JSON Writing Rules

- Choose either snake_case or camelCase and use it consistently.
- Include an explicit version field when possible.
- Include a last_updated date string (YYYY-MM-DD) when possible.
- Separate display text from machine identifiers.

Example schema:

```json
{
  "version": 1,
  "last_updated": "2026-07-28",
  "items": [
    {
      "id": "example_id",
      "name": "Example",
      "tags": ["tag1", "tag2"]
    }
  ]
}
```

## 7) UI Implementation Standards

When updating the website:

1. Prioritize scannable layout and quick navigation.
2. Ensure usability on both mobile and desktop.
3. Avoid unnecessary dependency additions.
4. Optimize for GitHub Pages static hosting.
5. Load data from local JSON files in the repository.

## 8) Copyright and Attribution Compliance Guide

When handling derivative content from NamuWiki:

1. Clearly separate source data and derived artifacts.
2. Store only the minimum text required for functionality.
3. Avoid redistributing unnecessary long-form source text.
4. Keep attribution-related notes in repository documents.
5. Comply with NamuWiki copyright policy (for example: CC BY-NC-SA 2.0 KR) and applicable laws.

If it is unclear whether storing original text is allowed, prefer structured factual data over long direct copies and confirm with the user.

## 9) Agent PR Checklist

Before completing work:

1. Was the pipeline order followed?
2. Were refined files updated before JSON?
3. Were server-side runtime dependencies avoided?
4. Are there no conflicts with compliance policies in README?
5. Does changed JSON parse correctly?

## 10) How to Respond to User Requests

When the user requests a data update:

1. Identify input source files.
2. Create/update refined files first.
3. Generate/update JSON from refined files.
4. Summarize exactly what changed and why.

When the user requests a web update:

1. Clarify the target screen/interaction.
2. Implement with minimal scoped changes.
3. Verify behavior in a static-site context.
4. Summarize behavior changes and data dependency impact.

Unless the user explicitly specifies different standards, apply this document as the default policy for this repository.
