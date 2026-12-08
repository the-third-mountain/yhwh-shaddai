"""Start one of the native YHWH terminal workspaces."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys


__version__ = "0.1.0"
RUNTIME = Path(__file__).resolve().parent / "runtime"


def _build(cache: Path) -> Path:
    source = RUNTIME / "lib" / "shdi"
    make = shlex.split(os.environ.get("MAKE", "make"))
    compiler = shlex.split(os.environ.get("CC", "cc"))
    if not make or not shutil.which(make[0]) or not compiler or not shutil.which(compiler[0]):
        raise RuntimeError("Install GNU Make and a C compiler to build the terminal workspace.")
    # Use one directory per native source version. Make chooses its text,
    # FreeType, or DRM subdirectory according to the host's dependencies.
    digest = hashlib.sha256()
    for filename in sorted(source.iterdir()):
        if filename.name == "Makefile" or filename.suffix in {".c", ".h"}:
            digest.update(filename.name.encode())
            digest.update(filename.read_bytes())
    build = cache / digest.hexdigest()[:20]
    command = [*make, "--no-print-directory", "-s", "-C", str(source), f"BUILD={build}", "program"]
    result = subprocess.run(command, check=True, stdout=subprocess.PIPE, text=True)
    return Path(result.stdout.strip())


def run(client: str, args: list[str] | None = None) -> int:
    """Run the named layout using the same installed native workspace."""
    if args is None:
        args = sys.argv[1:]
    name = f"yhwh-{client}"
    description = {
        "shaddai": "Shaddai, the terminal workspace",
        "baal": "Baal, the framed terminal workspace",
    }[client]
    if args in (["--help"], ["-h"]):
        print(f"{name} — {description}\n\n"
              f"Usage: {name} [--text | --drm] [PATH]\n"
              f"       {name} --snapshot WIDTHxHEIGHT [--ppm FILE] [PATH]\n"
              f"       {name} play -- FILE ...\n"
              f"       {name} console -- COMMAND ...\n\n"
              "F1 opens Help. F10 quits.\n"
              "--rc FILE selects a shared Bash startup file.\n"
              "--prefix DIR selects the user prefix. --launcher opens the configured default directory.\n"
              "--font FILE and --font-size PIXELS select the pixel renderer font.\n"
              "--doctor checks workspace startup without opening a terminal.\n"
              "--smooth requires FbTerm and a numbered Linux console.")
        return 0
    if args == ["--version"]:
        print(f"{name} {__version__}")
        return 0

    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "yhwh" / "terminal"
    try:
        if os.name != "posix":
            raise RuntimeError("The native terminal workspace requires a Unix host.")
        program = Path(os.environ["YHWH_SHADDAI_NATIVE"]) if os.environ.get("YHWH_SHADDAI_NATIVE") else _build(cache)
        environment = {
            **os.environ,
            "YHWH_RUNTIME_ROOT": str(RUNTIME),
            "YHWH_TERM_PROGRAM": client,
            "YHWH_INTERFACE": client,
            "YHWH_TERMINAL_LAUNCHER": os.path.abspath(sys.argv[0]),
        }
        os.execve(program, [str(program), f"--client={client}", *args], environment)
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"{name}: {error}", file=sys.stderr)
        return 1


def main() -> int:
    return run("shaddai")
