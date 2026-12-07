"""Print the numbers this skill reads. Reads CSV files, writes nothing."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from paid_media.creatives import main  # noqa: E402

main()
