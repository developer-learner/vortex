"""Starts Splash inside the macOS sandbox described in splash.sb.

A sealed engine answers programs on this Mac through its own port. It cannot
reach the internet or another local service, read the user's files, write
outside its own folders, or start other programs. The catalog's launch command
is left as it is, so a model's identity does not change.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from .catalog import CatalogEntry

__all__ = ["RULES", "sealed_command"]

RULES = Path(__file__).with_name("splash.sb")
SANDBOX_EXEC = "/usr/bin/sandbox-exec"
OFFLINE = "--offline"
DARWIN_USER_TEMP_DIR = 65537  # _CS_DARWIN_USER_TEMP_DIR in unistd.h; Python has no name for it


def _user_folder() -> str:
    """This user's /private/var/folders/xx/yyy, which holds scratch files and the GPU's cache."""
    return str(Path(os.path.realpath(os.confstr(DARWIN_USER_TEMP_DIR) or "/private/tmp")).parent)


def sandbox_prefix(port: int) -> list[str]:
    """The argv that puts whatever follows it behind the wall, listening on *port* only."""
    home = os.path.realpath(Path.home())
    values = {
        "LISTEN": f"localhost:{port}",
        "HOME": home,
        "TMP": _user_folder(),
        "SPLASH": f"{home}/Library/Application Support/Splash",
        "LMSTUDIO": f"{home}/.lmstudio/models",
        "HF": f"{home}/.cache/huggingface/hub",
    }
    prefix = [SANDBOX_EXEC]
    for key, value in values.items():
        prefix += ["-D", f"{key}={value}"]
    return [*prefix, "-f", str(RULES)]


def sealed_command(entry: CatalogEntry) -> list[str]:
    """The command to spawn for *entry*: Splash behind the wall, anything else unchanged."""
    command = list(entry.launch_command)
    if sys.platform != "darwin" or Path(command[0]).name != "splash":
        return command
    if "--model-dir" not in command and OFFLINE not in command:
        command.append(OFFLINE)  # it has no way to ask Hugging Face, so it must not wait for an answer
    return [*sandbox_prefix(entry.port), *command]
