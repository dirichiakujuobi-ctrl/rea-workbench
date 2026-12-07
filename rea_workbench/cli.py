from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .scanner import analyze_target, render_markdown


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rea-workbench",
        description="Inspect a selected project locally and export source-linked evidence.",
    )
    parser.add_argument("target", help="A project directory, source file, or Android APK you may inspect")
    parser.add_argument("--format", choices=("json", "markdown"), default="json", help="Report format (default: json)")
    parser.add_argument("--out", type=Path, help="Write the report to this file instead of standard output")
    parser.add_argument("--version", action="version", version=f"rea-workbench {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = analyze_target(Path(args.target))
        rendered = render_markdown(report) if args.format == "markdown" else json.dumps(report, indent=2, ensure_ascii=False)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(rendered + "\n", encoding="utf-8")
            print(f"Saved {args.format} evidence report to {args.out}", file=sys.stderr)
        else:
            print(rendered)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"rea-workbench: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
