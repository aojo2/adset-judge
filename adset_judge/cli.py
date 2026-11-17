"""CLI entry point: adset-judge report <csv> --margin 0.6"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .parser import parse_csv
from .rules import judge_all
from .report import render_terminal_table, render_html_report


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="adset-judge",
        description="Read a Meta Ads Manager CSV export and decide kill / keep / scale per ad set.",
    )
    sub = parser.add_subparsers(dest="command")

    report_cmd = sub.add_parser("report", help="Analyze a CSV export and produce verdicts.")
    report_cmd.add_argument("csv", help="Path to the Meta Ads Manager CSV export.")
    report_cmd.add_argument(
        "--margin",
        type=float,
        required=True,
        help="Gross margin as a decimal (e.g. 0.6 for 60%%). Used to compute break-even ROAS per ad set.",
    )
    report_cmd.add_argument(
        "--html",
        type=str,
        default=None,
        help="Path to write the HTML report. Defaults to <csv-stem>_report.html.",
    )

    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    if args.command == "report":
        csv_path = Path(args.csv)
        if not csv_path.exists():
            print(f"Error: file not found: {csv_path}", file=sys.stderr)
            sys.exit(1)

        if args.margin <= 0 or args.margin > 1:
            print("Error: --margin must be between 0 (exclusive) and 1 (inclusive).", file=sys.stderr)
            sys.exit(1)

        rows = parse_csv(str(csv_path))
        if not rows:
            print("No ad set data found in the CSV.", file=sys.stderr)
            sys.exit(1)

        verdicts = judge_all(rows, args.margin)

        render_terminal_table(verdicts)

        html_path = args.html or str(csv_path.stem) + "_report.html"
        render_html_report(verdicts, html_path, margin=args.margin)
        print(f"\nHTML report saved to: {html_path}")


if __name__ == "__main__":
    main()
