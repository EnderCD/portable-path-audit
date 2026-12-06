# Portable Path Audit

Catch asset paths that work on a case-sensitive filesystem but may fail to check out or copy onto Windows, or collide on a case-insensitive filesystem. The tool reads directory entries only. No renames or installs.

Requires Python 3.10 or later. Run from the project directory:

```sh
python portable_path_audit.py ./assets
python portable_path_audit.py --include-hidden ./assets
python -m unittest discover -v
```

On Windows, use `py` if `python` is not on PATH.

Checks reserved Windows device names (even with extensions), forbidden characters, trailing spaces and dots, 255-unit UTF-16 component length, and sibling-name collisions after case folding, Unicode NFC normalization and trimming trailing spaces/dots. Collision checks are intentionally conservative and may flag pairs your particular filesystem can represent. This is not a complete emulator of Windows path semantics or legacy full-path length limits. It never descends into directory symlinks, skips directories called `.git`, and excludes other dot-prefixed entries by default.

Exit codes: **0** clean, **1** issues found, **2** invalid arguments or an unreadable scan directory. MIT licensed.
