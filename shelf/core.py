"""Planning, applying and undoing moves. No file is ever overwritten."""
from __future__ import annotations

import fnmatch
import json
import os
import shutil
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

JOURNAL = ".shelf-journal.jsonl"


@dataclass(frozen=True)
class Rule:
    match: str          # glob, matched case-insensitively against the file name
    to: str             # destination folder template, relative to the root

    def target(self, path: Path) -> Path:
        mtime = datetime.fromtimestamp(path.stat().st_mtime)
        folder = self.to.format(
            year=f"{mtime:%Y}", month=f"{mtime:%m}", ext=path.suffix.lstrip(".").lower() or "none"
        )
        if Path(folder).is_absolute() or ".." in Path(folder).parts:
            raise ValueError(f"rule destination must stay inside the root: {self.to!r}")
        return Path(folder) / path.name


@dataclass(frozen=True)
class Move:
    src: Path
    dst: Path
    status: str          # "move", "in-place" or "conflict"


def load_rules(path: Path) -> list[Rule]:
    import tomllib

    data = tomllib.loads(path.read_text(encoding="utf-8"))
    rules = [Rule(r["match"], r["to"]) for r in data.get("rule", [])]
    if not rules:
        raise ValueError(f"{path} defines no [[rule]] entries")
    return rules


def plan(root: Path, rules: list[Rule]) -> list[Move]:
    """Decide where every top-level file in ``root`` should go. Touches nothing."""
    moves: list[Move] = []
    claimed: set[Path] = set()
    for path in sorted(p for p in root.iterdir() if p.is_file() and not p.name.startswith(".")):
        rule = next((r for r in rules if fnmatch.fnmatch(path.name.lower(), r.match.lower())), None)
        if rule is None:
            continue
        dst = root / rule.target(path)
        if dst == path:
            moves.append(Move(path, dst, "in-place"))
        elif dst.exists() or dst in claimed:
            moves.append(Move(path, dst, "conflict"))
        else:
            claimed.add(dst)
            moves.append(Move(path, dst, "move"))
    return moves


def apply(root: Path, moves: list[Move]) -> int:
    """Carry out the "move" entries and journal each one so it can be undone."""
    done = 0
    batch = int(time.time() * 1000)
    with open(root / JOURNAL, "a", encoding="utf-8") as journal:
        for m in moves:
            if m.status != "move" or m.dst.exists():
                continue
            m.dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(os.fspath(m.src), os.fspath(m.dst))
            journal.write(json.dumps({"batch": batch, "src": str(m.src.relative_to(root)),
                                      "dst": str(m.dst.relative_to(root))}) + "\n")
            done += 1
    return done


def undo(root: Path) -> int:
    """Reverse the most recent batch in the journal. Skips anything that changed since."""
    jpath = root / JOURNAL
    if not jpath.exists():
        return 0
    entries = [json.loads(line) for line in jpath.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not entries:
        return 0
    last = entries[-1]["batch"]
    restored = 0
    for e in reversed([e for e in entries if e["batch"] == last]):
        src, dst = root / e["src"], root / e["dst"]
        if dst.exists() and not src.exists():
            shutil.move(os.fspath(dst), os.fspath(src))
            restored += 1
            parent = dst.parent
            while parent != root:           # remove folders this batch left empty
                try:
                    parent.rmdir()
                except OSError:
                    break
                parent = parent.parent
    keep = [e for e in entries if e["batch"] != last]
    jpath.write_text("".join(json.dumps(e) + "\n" for e in keep), encoding="utf-8")
    return restored
