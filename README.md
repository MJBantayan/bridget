# Bridget

**Your GitHub librarian.**

![CI](https://github.com/MJBantayan/bridget/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.12-blue.svg)
![Lint: ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)

A CLI that scans a folder of PDFs and sorts them by public-domain *confidence* so a personal library never gets pushed to a public place with a copyrighted book sitting in it by accident. It also checks file sizes before you commit, so a push never gets 99% of the way through a large upload only to fail on GitHub's file size limit.

## The problem this solves

Anyone building a public GitHub repo of "shareable" books runs into the same risk: it's easy to be wrong about what's actually public domain. An ISBN doesn't tell you copyright status. Edition numbers don't either. Getting it wrong in the direction of "sharing" is the mistake that matters.

Bridget never decides something is safe to share it only flags that there's *strong, checkable evidence* for it, and defaults everything else to a "needs review" pile that a human needs to look at. It's a safety net for what **not** to publish.
## How classification works

For each PDF, Bridget extracts the metadata (embedded PDF title/author, any ISBN found in the first few pages of text) and, optionally, looks the ISBN up against [Open Library](https://openlibrary.org/dev/docs/api/books)'s free API for a real title/author/publication year. A book is verdicted `public_domain` only if:

1. **It matches the bundled catalog of known public-domain works** (currently ~15 well-known classics sourced from Project Gutenberg, in `bridget/data/known_public_domain.json` — easy to extend), or
2. **It was published in the US 95+ years ago** (a rolling cutoff — the US uses a simple "published before a certain year" rule, currently applying to anything published before 1930).

Everything else like no ISBN found, no catalog match, an unsupported jurisdiction, a corrupt PDF, comes back as `needs_review`. That is by design since most of the world uses a "life of the author plus 70 years" copyright term, which needs the author's death date, not just a publication year, which are information this tool has no reliable way to get from a PDF. Rather than guess, unsupported jurisdictions rely on catalog matching alone.

**This is a heuristic aid, not legal advice.** Always verify before actually publishing anything based on a `public_domain` verdict.

## Quick start (no setup required)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest -v

# generates a tiny synthetic PDF library — no real files needed
.venv/bin/python scripts/generate_demo_library.py
.venv/bin/python -m bridget.cli scan --folder demo_library --country US --no-lookup
```

Expected output: 1 book (`Pride and Prejudice`) verdicted `public_domain` via the catalog match, 1 modern textbook and 1 deliberately-corrupted file both verdicted `needs_review`.

## Real usage

```bash
# scan your own library (uses Open Library for ISBN lookups by default)
python -m bridget.cli scan --folder ~/Books --country US --output-dir out

# review out/report.json and out/public_domain.bib yourself, then:
python -m bridget.cli sort --report out/report.json \
    --public-domain-dir ~/Books/public_domain \
    --needs-review-dir ~/Books/needs_review
# ^ dry run by default — prints what WOULD move, moves nothing

python -m bridget.cli sort --report out/report.json \
    --public-domain-dir ~/Books/public_domain \
    --needs-review-dir ~/Books/needs_review \
    --apply
# ^ actually moves the files
```

`scan` never touches your files, it only reads them and writes a report. `sort` is the only command that moves anything, and even then only after you explicitly pass `--apply`.

## Never get a push that fails at 99%

GitHub hard-blocks any single file over 100MB and warns starting at 50MB. On a slow connection or a big batch of PDFs, finding that out mid-upload is painful! The fix is catching it before the upload even starts!

**One-time setup**, right after cloning:

```bash
bash scripts/install-hooks.sh
```

From then on, every `git commit` is automatically size-checked. A commit containing a file over 100MB is blocked immediately, with the offending file(s) named, before anything touches the network:

```
[BLOCKED] huge_scan.pdf -- 157,286,400 bytes exceeds GitHub's 104,857,600-byte hard limit

Checked 6 file(s): 1 blocked, 0 warned, 5 ok.

Commit blocked -- remove or Git-LFS-track the file(s) above, then commit again.
```

You can also run the check manually, any time, without committing:

```bash
# check every file in a folder (e.g. before you even `git add` anything)
python -m bridget.cli check-size --folder ~/Books

# check only what's currently staged
python -m bridget.cli check-size --staged

# override the thresholds if you have a different limit (e.g. a self-hosted GitHub Enterprise instance)
python -m bridget.cli check-size --folder ~/Books --hard-limit-mb 200 --soft-limit-mb 100
```

`check-size` exits non-zero when anything is blocked, so it's safe to use in a script or another CI step, not just the bundled hook.

## Output

- **`report.json`** — every scanned file, its extracted metadata, verdict, confidence, and the exact reasoning behind it.
- **`public_domain.bib`** — a BibTeX bibliography containing *only* the entries verdicted `public_domain`. Since it's just metadata (title, author, year, ISBN), not the books themselves, it's the one output safe to commit to a public repo.

## Architecture

```
folder of PDFs
      |
      v
pdf_metadata.py  -- extract embedded title/author + regex-scan for ISBNs (checksum-validated)
      |
      v
lookup.py        -- optional Open Library ISBN lookup (real title/author/year)
      |
      v
classify.py      -- catalog match? -> public_domain (high confidence)
                     US age rule?   -> public_domain (high confidence)
                     otherwise      -> needs_review (default, always)
      |
      v
report.py        -- report.json (everything) + public_domain.bib (public-domain only)
      |
      v
mover.py          -- (separate `sort` command) moves files per the report, dry-run by default

size_guard.py     -- (separate `check-size` command + pre-commit hook) checks file sizes
                     against GitHub's limits -- stdlib-only, no dependency on the pipeline above
```

`lookup.py`'s `OpenLibraryLookup` (real HTTP calls) and `FixtureLookup` (static dict) share one interface, so every test in this repo runs against fake data: no network calls, no real PDFs required to prove the logic is correct.

## This repo contains no books

Only code, a small bundled list of well-known public-domain *titles/authors* (metadata, not content), and tests. Point the tool at your own local library: nothing here assumes or ships any actual PDF content.

## License

MIT - see [LICENSE](LICENSE).