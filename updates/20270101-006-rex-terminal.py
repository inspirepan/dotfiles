"""Install the Rex terminfo entry without letting Rex rewrite SSH configuration."""

import json
import os
import shutil
import subprocess

DESCRIPTION = "Rex 可用时安装 xterm-rex terminfo；SSH 守卫由 Stow 管理"


def entry_setup(rex, home, *options):
    try:
        return subprocess.run(
            [rex, "--autostart=false", "terminfo", "setup", "--entry-only", "--json", *options],
            env={**os.environ, "HOME": str(home)},
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    except subprocess.CalledProcessError as error:
        raise RuntimeError(f"Rex terminfo 命令失败：{error.stderr.strip()}") from error


def check(repository, home):
    rex = shutil.which("rex")
    if not rex:
        return True
    result = json.loads(entry_setup(rex, home, "--dry-run"))
    return result["entry"]["status"] == "already installed"


def apply(repository, home):
    rex = shutil.which("rex")
    if rex:
        entry_setup(rex, home)
