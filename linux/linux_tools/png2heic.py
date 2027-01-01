#!/usr/bin/env python3
"""
================================================================================
png2heic.py — Convert PNG images to real HEIC files on macOS (via sips)
================================================================================

DESCRIPTION:
    Companion to heic2png.py, doing the opposite: converts one or more PNG
    images to HEIC using the macOS built-in `sips` command.

    Inputs are files and/or directories given as positional arguments.
    For every input the script:
      1. Reads the file's REAL format with `file` (the extension is only a
         label: a .jpg renamed to .png is still JPEG inside).
      2. Converts it with: sips -s format heic SRC --out DST
      3. Verifies the result really is HEIF with `file`.

    Originals are never modified, moved or deleted. Output goes to a `heic/`
    subfolder next to each source file (or to --out-dir). Existing HEIC files
    are skipped unless --overwrite is given.

REQUIREMENTS:
    - Python 3.6+  (stdlib only — no pip installs needed)
    - macOS binaries: sips, file
    - none (files/env vars)

DEPENDENCIES:
    stdlib only — no external packages required.

CAVEATS:
    - macOS only (sips is not available on Linux or Windows).
    - HEIC is lossy: converting a PNG to HEIC re-compresses the image. Keep the
      PNG if you need a pixel-exact copy. A HEIC made from a PNG is usually
      smaller, but with --quality best it can be larger than the source.
    - Only the content type is trusted, not the extension. A file ending in
      .png that is not PNG inside is skipped with a warning.
    - Directory scans look at *.png by default. Use --any-ext to inspect every
      file (catches PNG files that were renamed).
    - Source files with the same stem in one folder (a.png and a.PNG) map to
      the same HEIC name; the second one is skipped with a warning.
    - HEIC is not displayed by every viewer or Markdown preview; for documents
      keep PNG (see heic2png.py).

REFERENCE:
    - man sips
    - man file
    - heic2png.py (the opposite conversion)

USAGE:
    python3 png2heic.py [OPTIONS] PATH [PATH ...]

    Options:
      -o, --out-dir DIR    Write all HEICs to DIR (default: heic/ beside each source)
      -q, --quality Q      HEIC quality: low|normal|high|best or 1-100 (default: sips default)
      -r, --recursive      Descend into subfolders of directory inputs
      --any-ext            Inspect every file in directories, not just .png
      --overwrite          Replace existing HEIC files in the output folder
      -n, --dry-run        Show what would be done; write nothing
      -v, --verbose        Show skipped files and the sips commands
      --help               Show this help message and exit

EXAMPLES:
    python3 png2heic.py --help
    python3 png2heic.py ~/Pictures/screenshots
    python3 png2heic.py shot1.png shot2.png
    python3 png2heic.py -r -q 80 --out-dir ./converted ~/Pictures/screenshots
    python3 png2heic.py --dry-run --any-ext ./images

AUTHOR:  devesplab
CREATED: Fri 2026Nov27
VERSION: 1.0.0

-------------------------------------------------------------------------------
Revision History:

Date: Fri 2026Nov27
Author: devesplab
Reason for change: initial version (companion of heic2png.py)

================================================================================
"""

import argparse
import os
import shutil
import subprocess
import sys
from datetime import datetime
from typing import Iterator, List, Optional, Set, Tuple


# ---------------------------------------------------------------------------
# ANSI color helpers — stdout only, never written to file output
# ---------------------------------------------------------------------------
#   colorize(text, color) wraps text in ANSI escape codes only when stdout
#   is a real TTY. When output is piped or redirected, raw text is returned
#   unchanged — no escape sequences leak into output files or logs.

ANSI = {
    "reset":       "\033[0m",
    "bold":        "\033[1m",
    "red":         "\033[31m",
    "yellow":      "\033[33m",
    "green":       "\033[32m",
    "blue":        "\033[34m",
    "cyan":        "\033[36m",
    "white":       "\033[97m",
    "bold_red":    "\033[1;31m",
    "bold_green":  "\033[1;32m",
    "bold_yellow": "\033[1;33m",
    "bold_blue":   "\033[1;34m",
    "bold_cyan":   "\033[1;36m",
    "bold_white":  "\033[1;97m",
}


def colorize(text: str, color: str) -> str:
    """Wrap text in ANSI color codes only when stdout is a real TTY."""
    if not sys.stdout.isatty():
        return text
    code = ANSI.get(color, "")
    return f"{code}{text}{ANSI['reset']}" if code else text


# ---------------------------------------------------------------------------
# Logging functions
# ---------------------------------------------------------------------------

def log_info(msg: str) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {colorize('[INFO]', 'blue')} {msg}")


def log_success(msg: str) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {colorize('[SUCCESS]', 'bold_green')} {msg}")


def log_warning(msg: str) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {colorize('[WARNING]', 'bold_yellow')} {msg}")


def log_error(msg: str) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {colorize('[ERROR]', 'bold_red')} {msg}", file=sys.stderr)


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEFAULT_OUT_SUBDIR = "heic"
PNG_EXTENSIONS = (".png",)
QUALITY_NAMES = ("low", "normal", "high", "best")
SUBPROCESS_TIMEOUT = 120  # seconds per sips / file call


# ---------------------------------------------------------------------------
# Preflight checks
# ---------------------------------------------------------------------------

def preflight_check() -> None:
    """
    Verify all runtime requirements are satisfied before doing any work.

    Checks:
      1. Python version — must be 3.6 or higher
      2. Platform — macOS (sips is a macOS tool)
      3. Required binaries — sips, file

    Exits with a non-zero status and a clear message on failure.
    """
    errors = []

    # 1. Python version
    if sys.version_info < (3, 6):
        errors.append(
            f"  [FAIL] Python 3.6+ required — found {sys.version.split()[0]}\n"
            f"         Upgrade: brew install python3"
        )

    # 2. Platform
    if sys.platform != "darwin":
        errors.append(
            f"  [FAIL] macOS required — found platform '{sys.platform}'\n"
            f"         sips is only available on macOS"
        )

    # 3. Required binaries
    for tool in ("sips", "file"):
        if shutil.which(tool) is None:
            errors.append(
                f"  [FAIL] {tool} not found in PATH\n"
                f"         Both sips and file ship with macOS; check your PATH"
            )

    if errors:
        sep = colorize("=" * 60, "bold_red")
        print(sep)
        print(colorize("PREFLIGHT CHECK FAILED", "bold_red"))
        print(sep)
        for msg in errors:
            print(msg.replace("[FAIL]", colorize("[FAIL]", "bold_red")))
        print(sep)
        print(colorize("Resolve the issue(s) above and re-run the script.", "yellow"))
        sys.exit(1)


# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------

def parse_quality(value: str) -> str:
    """argparse type: accept low|normal|high|best or an integer 1-100."""
    text = value.strip().lower()
    if text in QUALITY_NAMES:
        return text
    if text.isdigit() and 1 <= int(text) <= 100:
        return text
    raise argparse.ArgumentTypeError(
        f"invalid quality '{value}' (use low|normal|high|best or 1-100)"
    )


def parse_args() -> argparse.Namespace:
    """
    Parse command-line arguments.

    Returns an argparse.Namespace with all parsed values.
    """
    parser = argparse.ArgumentParser(
        prog=os.path.basename(__file__),
        description=(
            "png2heic — convert PNG images to real HEIC files (macOS sips)\n"
            "------------------------------------------------------------------\n"
            "Detects the true image format with `file`, converts with `sips`,\n"
            "writes to a heic/ subfolder, and never touches the originals.\n"
            "No external Python packages required — stdlib only."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "EXAMPLES\n"
            "--------\n"
            "  python3 png2heic.py ~/Pictures/screenshots\n"
            "  python3 png2heic.py shot1.png shot2.png\n"
            "  python3 png2heic.py -r -q 80 --out-dir ./converted ~/Pictures/screenshots\n"
            "  python3 png2heic.py --dry-run --any-ext ./images\n"
            "\n"
            "Exit codes: 0 = all converted/skipped cleanly, 1 = one or more errors."
        ),
    )

    parser.add_argument(
        "paths", nargs="+", metavar="PATH",
        help="PNG file(s) and/or directory(ies) to convert",
    )
    parser.add_argument(
        "-o", "--out-dir", type=str, default=None, metavar="DIR",
        help=f"Write all HEICs to DIR (default: '{DEFAULT_OUT_SUBDIR}/' beside each source file)",
    )
    parser.add_argument(
        "-q", "--quality", type=parse_quality, default=None, metavar="Q",
        help="HEIC quality: low|normal|high|best or 1-100 (default: sips default)",
    )
    parser.add_argument(
        "-r", "--recursive", action="store_true",
        help="Descend into subfolders of directory inputs",
    )
    parser.add_argument(
        "--any-ext", action="store_true",
        help="In directories, inspect every file by content, not just *.png",
    )
    parser.add_argument(
        "--overwrite", action="store_true",
        help="Replace existing HEIC files in the output folder (default: skip them)",
    )
    parser.add_argument(
        "-n", "--dry-run", action="store_true",
        help="Show what would be done without writing anything",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true",
        help="Show skipped files and the sips commands run",
    )

    return parser.parse_args()


# ---------------------------------------------------------------------------
# Business logic functions
# ---------------------------------------------------------------------------

def run_cmd(cmd: List[str]) -> Tuple[int, str, str]:
    """
    Run a command and return (returncode, stdout, stderr).

    Uses stdout/stderr pipes (not capture_output) so it works on Python 3.6.
    Timeouts and missing binaries are reported as non-zero return codes.
    """
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            timeout=SUBPROCESS_TIMEOUT,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except subprocess.TimeoutExpired:
        return 124, "", f"timed out after {SUBPROCESS_TIMEOUT}s: {' '.join(cmd)}"
    except OSError as e:
        return 127, "", str(e)


def detect_format(path: str) -> str:
    """
    Return the real content description of a file, from `file -b`.

    Example: 'PNG image data, 3840 x 2160, 8-bit/color RGB, non-interlaced'
    or 'ISO Media, HEIF Image HEVC Main or Main Still Picture Profile'.
    Returns an empty string if `file` fails.
    """
    rc, out, _ = run_cmd(["file", "-b", path])
    return out if rc == 0 else ""


def is_heif(description: str) -> bool:
    """True when a `file -b` description says the content is HEIF/HEIC."""
    upper = description.upper()
    return "HEIF" in upper or "HEIC" in upper


def is_png(description: str) -> bool:
    """True when a `file -b` description says the content is PNG."""
    return description.startswith("PNG image data")


def iter_directory(directory: str, recursive: bool, any_ext: bool) -> Iterator[str]:
    """
    Yield candidate file paths inside a directory (sorted, hidden items skipped).

    By default only *.png names are candidates; any_ext yields all regular
    files so mislabeled PNG files can be found by content.
    """
    if recursive:
        for root, dirs, files in os.walk(directory):
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            for name in sorted(files):
                if name.startswith("."):
                    continue
                if any_ext or name.lower().endswith(PNG_EXTENSIONS):
                    yield os.path.join(root, name)
    else:
        for name in sorted(os.listdir(directory)):
            full = os.path.join(directory, name)
            if name.startswith(".") or not os.path.isfile(full):
                continue
            if any_ext or name.lower().endswith(PNG_EXTENSIONS):
                yield full


def collect_inputs(args: argparse.Namespace) -> List[Tuple[str, bool]]:
    """
    Expand the PATH arguments into a de-duplicated list of (file, explicit).

    'explicit' is True for files named directly on the command line, so a
    non-PNG explicit file gets a warning instead of a silent skip.
    """
    log_info(f"Function: {collect_inputs.__name__}")
    found = []  # type: List[Tuple[str, bool]]
    seen = set()  # type: Set[str]

    for raw in args.paths:
        path = os.path.abspath(os.path.expanduser(raw))
        if os.path.isdir(path):
            for item in iter_directory(path, args.recursive, args.any_ext):
                if item not in seen:
                    seen.add(item)
                    found.append((item, False))
        elif os.path.isfile(path):
            if path not in seen:
                seen.add(path)
                found.append((path, True))
        else:
            log_error(f"Not found: {raw}")
            found.append((path, True))  # counted as an error later
            seen.add(path)

    return found


def output_path_for(src: str, out_dir: Optional[str]) -> str:
    """Return the HEIC destination path for a source file."""
    base = os.path.splitext(os.path.basename(src))[0] + ".heic"
    folder = os.path.abspath(os.path.expanduser(out_dir)) if out_dir \
        else os.path.join(os.path.dirname(src), DEFAULT_OUT_SUBDIR)
    return os.path.join(folder, base)


def convert_one(src: str, dst: str, quality: Optional[str], verbose: bool) -> Tuple[bool, str]:
    """
    Convert src to dst with sips and verify the result is a real HEIC.

    The conversion is written to a hidden temporary .heic file next to dst and
    moved into place only on success, so a failed run never leaves a broken
    HEIC behind. Returns (ok, message).
    """
    folder = os.path.dirname(dst)
    tmp = os.path.join(folder, "." + os.path.basename(dst) + ".partial.heic")
    cmd = ["sips", "-s", "format", "heic"]
    if quality:
        cmd += ["-s", "formatOptions", quality]
    cmd += [src, "--out", tmp]
    if verbose:
        log_info("Running: " + " ".join(cmd))

    try:
        rc, _, err = run_cmd(cmd)
        if rc != 0:
            return False, f"sips failed (exit {rc}): {err or 'no error text'}"
        if not os.path.isfile(tmp):
            return False, "sips reported success but wrote no file"
        if not is_heif(detect_format(tmp)):
            return False, "output is not HEIF data after conversion"
        os.replace(tmp, dst)
        return True, "converted"
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def convert_all(inputs: List[Tuple[str, bool]], args: argparse.Namespace) -> Tuple[int, int, int]:
    """
    Process every input and return (converted, skipped, failed).

    Args:
        inputs: (path, explicit) pairs from collect_inputs().
        args:   Parsed command-line arguments.
    """
    log_info(f"Function: {convert_all.__name__}")
    converted = skipped = failed = 0
    claimed = {}  # type: dict   # dst -> src that owns it in this run

    for src, explicit in inputs:
        name = os.path.basename(src)

        if not os.path.isfile(src):
            failed += 1  # already reported by collect_inputs()
            continue

        desc = detect_format(src)
        if not desc:
            log_error(f"{name}: could not read file type with `file`")
            failed += 1
            continue

        if not is_png(desc):
            if is_heif(desc):
                msg = f"{name}: already HEIC — skipped"
            else:
                msg = f"{name}: not PNG (found: {desc[:70]}) — skipped"
            if explicit or args.verbose or name.lower().endswith(PNG_EXTENSIONS):
                log_warning(msg)
            skipped += 1
            continue

        dst = output_path_for(src, args.out_dir)

        if os.path.realpath(dst) == os.path.realpath(src):
            log_error(f"{name}: output would overwrite the source — choose another --out-dir")
            failed += 1
            continue

        if dst in claimed:
            log_warning(f"{name}: output name collides with {os.path.basename(claimed[dst])} — skipped")
            skipped += 1
            continue
        claimed[dst] = src

        if os.path.exists(dst) and not args.overwrite:
            log_warning(f"{name}: {dst} exists — skipped (use --overwrite)")
            skipped += 1
            continue

        if args.dry_run:
            log_info(f"[dry-run] {src} -> {dst}")
            converted += 1
            continue

        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
        except OSError as e:
            log_error(f"{name}: cannot create output folder: {e}")
            failed += 1
            continue

        ok, msg = convert_one(src, dst, args.quality, args.verbose)
        if ok:
            log_success(f"{name} -> {dst}")
            converted += 1
        else:
            log_error(f"{name}: {msg}")
            failed += 1

    return converted, skipped, failed


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    preflight_check()
    args = parse_args()

    log_info(f"Starting {os.path.basename(__file__)}")
    if args.dry_run:
        log_info("Dry-run mode — nothing will be written")

    inputs = collect_inputs(args)
    if not inputs:
        log_warning("No candidate files found (try --any-ext or check the path)")
        sys.exit(0)

    converted, skipped, failed = convert_all(inputs, args)

    label = "would convert" if args.dry_run else "converted"
    log_info(f"Summary: {label}={converted} skipped={skipped} failed={failed}")

    if failed:
        log_error(f"{failed} item(s) failed")
        sys.exit(1)
    log_success("Done.")


if __name__ == "__main__":
    main()
