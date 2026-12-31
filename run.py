#!/usr/bin/env python3
"""Zero-install entry point: python3 run.py demo | evaluate ... | serve | verify ..."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))
from guardian.cli import main
if __name__ == "__main__":
    sys.exit(main())
