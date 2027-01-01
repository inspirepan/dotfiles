"""Install the shared zsh core without taking over personal startup files."""

import os
from pathlib import Path
import shutil
import tempfile

DESCRIPTION = "迁移 zsh 共享配置，保留普通本机 .zshrc"
CORE = Path(".config/zsh/dotfiles.zsh")
LOADER = 'source "$HOME/.config/zsh/dotfiles.zsh"'
LEGACY_OTTY = """
# Otty shell integration
if [[ -n "$OTTY_SHELL_INTEGRATION" && -r "$OTTY_SHELL_INTEGRATION/otty-integration.zsh" ]]; then
  source "$OTTY_SHELL_INTEGRATION/otty-integration.zsh"
fi
"""


def links_to(path, target):
    if not path.is_symlink() or os.path.abspath(path.parent / path.readlink()) != os.path.abspath(target):
        return False
    try:
        return path.resolve() == target.parent.resolve() / target.name
    except (OSError, RuntimeError):
        return False


def has_loader(path):
    if path.is_symlink() or not path.is_file():
        return False
    with path.open(encoding="utf-8", errors="surrogateescape", newline="") as stream:
        return stream.readline().rstrip("\n") == LOADER


def check(repository, home):
    source = repository / "zsh" / CORE
    return source.is_file() and links_to(home / CORE, source) and has_loader(home / ".zshrc")


def apply(repository, home):
    startup = home / ".zshrc"
    source = repository / "zsh" / CORE
    core = home / CORE
    legacy = links_to(startup, repository / "zsh/.zshrc")
    if not source.is_file():
        raise RuntimeError(f"缺少 zsh 共享配置：{source}")
    if os.path.lexists(core) and not links_to(core, source):
        raise RuntimeError(f"请先检查 zsh 共享配置路径，原内容已保留：{core}")
    has_local_loader = has_loader(startup)
    if os.path.lexists(startup) and not legacy and not has_local_loader:
        raise RuntimeError(f"请先备份并合并个人 .zshrc，把 {LOADER} 放在首行：{startup}")

    if not links_to(core, source):
        for directory in (home / ".config", core.parent):
            if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
                raise RuntimeError(f"请先检查 zsh 配置目录，原内容已保留：{directory}")
        core.parent.mkdir(parents=True, exist_ok=True)
        core.symlink_to(os.path.relpath(source, core.parent))

    if has_local_loader:
        return
    if not legacy:
        with startup.open("x", encoding="utf-8") as stream:
            stream.write(LOADER + "\n")
        return

    backups = home / ".local/state/dotfiles/backups"
    backups.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="zsh-", dir=backups))
    shutil.copy2(startup, directory / startup.name, follow_symlinks=False)
    with tempfile.TemporaryDirectory(prefix=".zshrc-", dir=home) as staging:
        replacement = Path(staging) / startup.name
        replacement.write_text(LOADER + "\n" + LEGACY_OTTY, encoding="utf-8")
        replacement.replace(startup)