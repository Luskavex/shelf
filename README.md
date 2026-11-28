# shelf

A rule-based file organiser for messy folders. It shows exactly what it will do, never
overwrites a file, and can undo its last run.

```console
$ shelf plan ~/Downloads
→ Invoice.pdf                      Documents/2026
→ IMG_2041.jpg                     Pictures/2026-03
! report.pdf                       Documents/2026
= notes.txt                        .

2 to move, 1 conflict(s). Run `shelf apply` to carry it out.
$ shelf apply ~/Downloads
$ shelf undo ~/Downloads
```

## Why

- **Plan first.** `plan` touches nothing; `apply` does exactly what the plan showed.
- **No overwrites.** If the destination exists, the file is reported as a conflict and left alone.
- **Undo.** Every applied move is written to `.shelf-journal.jsonl`; `shelf undo` reverses the
  last batch and removes folders it emptied.
- **Contained.** A rule can't send files outside the folder (`..` and absolute paths are refused).
- **No dependencies.** Standard library only, Python 3.11+.

## Install

```console
pip install git+https://github.com/Luskavex/shelf
```

## Rules

Put a `shelf.toml` in the folder (or pass `--rules`). See [`shelf.example.toml`](shelf.example.toml).
Rules are tried in order; matching is case-insensitive. Placeholders: `{year}`, `{month}`
(the file's modified time) and `{ext}`.

## Tests

```console
python -m unittest -v
```

## License

MIT
