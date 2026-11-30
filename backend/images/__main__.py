"""CLI check: python -m images "moon surface craters"."""

from __future__ import annotations

import asyncio
import json
import sys

from images import get_image


def main() -> int:
    query = " ".join(sys.argv[1:]).strip() or "moon surface craters"
    result = asyncio.run(get_image(query))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

