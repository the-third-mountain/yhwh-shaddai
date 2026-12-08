"""Install this checkout into a Python environment under a Unix prefix."""

import argparse
import fcntl
from pathlib import Path
import subprocess
import sys
import tomllib


def install(action: str, prefix: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    with (root / "pyproject.toml").open("rb") as project_file:
        project = tomllib.load(project_file)["project"]

    current = Path(sys.prefix).resolve()
    environment = prefix
    if prefix != current and not (prefix / "pyvenv.cfg").is_file():
        environment = prefix / "lib/yhwh/python"
    python = Path(sys.executable) if environment == current else environment / "bin/python"
    prefix.mkdir(parents=True, exist_ok=True)
    with (prefix / ".yhwh-python-install.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        links = [Path("bin") / name for name in project["scripts"]]
        links += [item.relative_to(root) for item in (root / "share/man").glob("man[1-9]/*") if item.is_file()]
        if action == "uninstall":
            if python.is_file():
                subprocess.run([python, "-m", "pip", "uninstall", "-y", project["name"]], check=True)
            if environment != prefix:
                for name in links:
                    link = prefix / name
                    if link.is_symlink() and link.readlink() == environment / name:
                        link.unlink()
            return

        if environment != prefix:
            for name in links:
                link = prefix / name
                if (link.exists() or link.is_symlink()) and not (link.is_symlink() and link.readlink() == environment / name):
                    raise FileExistsError(f"A different file already exists at {link}")

        if not python.is_file():
            subprocess.run([sys.executable, "-m", "venv", environment], check=True)
        command = [python, "-m", "pip", "install"]
        if action == "develop":
            command.append("--editable")
        subprocess.run([*command, root], check=True)
        if environment != prefix:
            for name in links:
                link = prefix / name
                if not link.is_symlink():
                    link.parent.mkdir(parents=True, exist_ok=True)
                    link.symlink_to(environment / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("install", "develop", "uninstall"))
    parser.add_argument("prefix", type=Path)
    args = parser.parse_args()
    try:
        install(args.action, args.prefix.expanduser().resolve())
    except (OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Installation: {error}")
