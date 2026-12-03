"""Command line: freight-order-demo [--scenario NAME] [--resolve] [--markdown PATH]."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from freight_order_demo.flow import SCENARIOS, run
from freight_order_demo.kit import KitError, load
from freight_order_demo.report import render_markdown, render_text


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="freight-order-demo",
        description="Follow one order reference from quote to order to handoff (MODEL data).",
    )
    parser.add_argument("--scenario", choices=SCENARIOS, default="regular")
    parser.add_argument(
        "--resolve",
        action="store_true",
        help="after a block, file the missing release and show the handoff resume",
    )
    parser.add_argument("--markdown", metavar="PATH", help="also write the trace as Markdown")
    parser.add_argument("--kit", metavar="PATH", help="local checkout of Control Before Scale")
    args = parser.parse_args(argv)
    try:
        kit = load(args.kit)
    except (KitError, OSError) as error:
        print(f"Could not load Control Before Scale: {error}", file=sys.stderr)
        return 2
    trace = run(args.scenario, resolve=args.resolve, kit=kit)
    print(render_text(trace), end="")
    if args.markdown:
        Path(args.markdown).write_text(render_markdown(trace), encoding="utf-8")
    return 0
