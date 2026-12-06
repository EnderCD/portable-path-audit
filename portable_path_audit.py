"""Check filenames in an asset tree for Windows portability and case collisions."""

import argparse
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

_INVALID = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_DEVICE = re.compile(r"(?:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[1-9¹²³])", re.I)


def audit(root, include_hidden=False):
    """Yield (relative name, reason) and propagate inaccessible-directory errors."""
    def raise_error(error):
        raise error

    for parent, dirs, files in os.walk(root, followlinks=False, onerror=raise_error):
        dirs[:] = sorted(n for n in dirs if n != ".git" and (include_hidden or not n.startswith(".")))
        names = sorted(dirs + [n for n in files if include_hidden or not n.startswith(".")])
        seen = {}
        for name in names:
            path = (Path(parent) / name).relative_to(root).as_posix()
            trimmed = name.rstrip(" .")
            if trimmed != name:
                yield path, "trailing space or period"
            if _INVALID.search(name):
                yield path, "Windows-disallowed character"
            if _DEVICE.fullmatch(trimmed.split(".", 1)[0].rstrip(" ")):
                yield path, "reserved Windows device name"
            if len(name.encode("utf-16-le", errors="surrogatepass")) // 2 > 255:
                yield path, "filename component exceeds 255 UTF-16 units"
            canonical = unicodedata.normalize("NFC", trimmed.casefold())
            if canonical in seen:
                yield path, f"portable-name collision with {json.dumps(seen[canonical])}"
            else:
                seen[canonical] = path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--include-hidden", action="store_true", help="include dot-prefixed names except .git")
    args = parser.parse_args(argv)
    if not args.directory.is_dir():
        parser.error("directory does not exist or is inaccessible")
    found = False
    try:
        for path, reason in audit(args.directory, args.include_hidden):
            print(f"{json.dumps(path)}: {reason}")
            found = True
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if not found:
        print("No portability issues found.")
    return int(found)


if __name__ == "__main__":
    raise SystemExit(main())
