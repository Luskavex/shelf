"""Command line: shelf plan|apply|undo [ROOT] [--rules FILE]"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .core import apply, load_rules, plan, undo

MARK = {"move": "→", "in-place": "=", "conflict": "!"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="shelf", description="Rule-based file organiser.")
    ap.add_argument("command", choices=["plan", "apply", "undo"])
    ap.add_argument("root", nargs="?", default=".", type=Path)
    ap.add_argument("--rules", type=Path, help="rules file (default: ROOT/shelf.toml)")
    ap.add_argument("--version", action="version", version=f"shelf {__version__}")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    if not root.is_dir():
        ap.error(f"not a folder: {root}")

    if args.command == "undo":
        print(f"restored {undo(root)} file(s)")
        return 0

    try:
        rules = load_rules(args.rules or root / "shelf.toml")
    except (OSError, ValueError, KeyError) as exc:
        print(f"shelf: {exc}", file=sys.stderr)
        return 2
    moves = plan(root, rules)
    for m in moves:
        print(f"{MARK[m.status]} {m.src.name:<32} {m.dst.parent.relative_to(root)}")
    conflicts = sum(m.status == "conflict" for m in moves)
    todo = sum(m.status == "move" for m in moves)
    if args.command == "plan":
        print(f"\n{todo} to move, {conflicts} conflict(s). Run `shelf apply` to carry it out.")
        return 0
    print(f"\nmoved {apply(root, moves)} file(s), skipped {conflicts} conflict(s). `shelf undo` reverts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
