"""bridget: sort a PDF library by public-domain confidence.

Points at a folder of PDFs, extracts what metadata it can (title, author,
ISBN), cross-references known public-domain catalogs and a simple
age-based rule, and produces a report + bibliography. Everything defaults
to "needs review" unless there's strong, verifiable evidence a work is
public domain -- this tool never guesses in favor of sharing.

This is a heuristic aid, not legal advice. Copyright rules vary by
jurisdiction and this tool implements a conservative age-based rule for
the US only; every other jurisdiction relies solely on catalog matches
against known public-domain works. Always verify before publishing
anything derived from a "public_domain" verdict.
"""

__version__ = "0.1.0"
