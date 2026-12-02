"""Command line: python -m fssai_checker path/to/label.txt"""

from __future__ import annotations

import argparse
import json
import sys

from fssai_checker.options import CheckOptions
from fssai_checker.report import render_markdown
from fssai_checker.screen import screen_text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Screen a packaged-food label against the FSSAI labelling regulations.")
    parser.add_argument("path", nargs="?", help="UTF-8 text file. Reads stdin when omitted.")
    parser.add_argument("--json", action="store_true", help="Print the machine-readable result.")
    parser.add_argument("--surface", default="unknown", choices=["unknown", "front", "full"])
    parser.add_argument("--package-area", default="standard", choices=["standard", "up_to_100", "under_30"])
    parser.add_argument("--imported", default="auto", choices=["auto", "yes", "no"])
    parser.add_argument("--nutrition-exempt", default="auto", choices=["auto", "yes", "no"])
    parser.add_argument("--non-retail", action="store_true")
    args = parser.parse_args(argv)
    if args.path:
        text = open(args.path, encoding="utf-8").read()
        source = args.path
    else:
        text = sys.stdin.read()
        source = "stdin"
    result = screen_text(
        text,
        CheckOptions(
            surface=args.surface,
            package_area=args.package_area,
            imported=args.imported,
            nutrition_exempt=args.nutrition_exempt,
            non_retail=args.non_retail,
        ),
        source=source,
    )
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(render_markdown(result))
    return 0 if result.overall == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
