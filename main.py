#!/usr/bin/env python3
from __future__ import annotations

import sys

from youload.cli import main


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nCancelled.")
        raise SystemExit(1)
