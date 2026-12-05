"""Render the number registry as paper_numbers.tex: one \\newcommand per
number quoted in the paper (prose, captions and table notes).

Run from adoption/: uv run python -I make_numbers_tex.py
The paper inputs the file; revision/check_numbers.py checks that it is
current and that no registered number survives as a typed literal.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_numbers  # noqa: E402


def main() -> int:
    nums = paper_numbers.numbers()
    Path(__file__).with_name("paper_numbers.tex").write_text(paper_numbers.render(nums))
    print(f"wrote paper_numbers.tex ({len(nums)} numbers)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
