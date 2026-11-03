# Upload staging: Nov 3, 2026

This tree preserves every unique file Mae uploaded. Nothing in it was executed.

| Path | Contents |
|---|---|
| `sources/manus/` | Four Manus bundles. Each zip is kept as-is next to an unpacked copy |
| `sources/unattributed/` | Polymarket whale copy-trade hive (zip + unpacked) |
| `research-pdfs/` | Manus research and skill PDFs; `off-topic/` holds the unrelated example PDFs |
| `skills/` | Skill-creator script and the off-topic example skill; `README.md` indexes the skills that live inside the bundles |
| `datasets/` | Index of the CSVs inside the bundles |
| `chat-notes/` | Summaries of pasted AI replies (not verbatim) |
| `docs/HIVE_REVIEW.md` | Full review, AI role map, architecture and phased plan |
| `INVENTORY.md` / `DUPLICATES.md` / `BINARIES.md` / `MEDIA.md` | Accounting for all 124 originals |

**Before committing:** the repo `.gitignore` rule `data/` hides `sources/manus/hive-grok-quant-research-bundle/data/`. Add `!sources/**/data/` to `.gitignore`, or use `git add -f` on that folder.
