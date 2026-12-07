"""Write the reports the skills read, for the sample account, to docs/examples.

    python -m paid_media.examples

The files are committed so that a reader can see what the model is given
without running anything, and CI checks that they match a fresh run.
"""

from __future__ import annotations

from datetime import date

from . import creatives, terms, weekly
from .data import ROOT, load

FOLDER = ROOT / "docs" / "examples"


def main() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    end = load()
    files = {
        "search-terms-france.md": terms.render(end, "FR"),
        "meta-ads-france.md": creatives.render(end, "FR"),
        "week-of-8-june.md": weekly.render(load(as_of=date(2026, 6, 14))),
        "week-of-1-june.md": weekly.render(load(as_of=date(2026, 6, 7))),
    }
    for name, text in files.items():
        (FOLDER / name).write_text(text.rstrip() + "\n", encoding="utf-8")
        print(f"Wrote {(FOLDER / name).relative_to(ROOT)}")


if __name__ == "__main__":
    main()
