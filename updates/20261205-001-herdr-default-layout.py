"""Sync Herdr app preferences without migrating layouts or CLI configuration."""

import json
import os
from pathlib import Path
import shutil
import tempfile

DESCRIPTION = "同步 Herdr app 的 Blue Light、快捷键和 Klaude 启动配置"
RETIRES = (
    "20261030-001-herdr-app",
    "20261030-002-klaude-menu-first",
    "20261030-003-personal-herdr-layout",
    "20261030-004-personal-herdr-mods",
    "20261030-005-native-herdr-keys",
    "20261030-006-klaude-agent-title",
    "20261030-007-klaude-pane-title",
    "20261030-008-responsive-agent-list",
    "20261030-009-agent-folder-label",
    "20261030-010-herdr-font-settings",
    "20261030-011-agent-session-title",
    "20261102-001-herdr-clear-screen",
    "20261102-002-herdr-blue-light",
    "20261102-003-herdr-interface-colors",
    "20261102-004-herdr-focus-border",
)

APP = Path(".config/herdr-app")
BACKUPS = Path(".local/state/dotfiles/backups")
LINKS = ("keys.json", "themes/blue-light.json", "themes/blue-light-dark.json")
LEGACY_FILES = ("themes/tokyo-night.json", "themes/tokyo-night-day.json") + tuple(
    f"mods/{mod}/{name}"
    for mod in ("klaude-menu", "klaude-tabs", "klaude-agents", "klaude-pane")
    for name in ("main.js", "mod.json")
)


def require_directory(path, home):
    parent = home
    for part in path.relative_to(home).parts:
        parent /= part
        if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
            raise RuntimeError(f"Herdr app 配置冲突，父路径不是普通目录：{parent}")


def points_to(path, source):
    destination = Path(os.path.abspath(path.parent / path.readlink()))
    # For removed files, compare the missing suffix and the existing parent.
    while True:
        try:
            return destination.samefile(source)
        except FileNotFoundError:
            if destination.name != source.name or destination == destination.parent:
                return False
            destination, source = destination.parent, source.parent


def target_kind(path, source):
    if path.is_symlink():
        if points_to(path, source):
            return "managed"
        raise RuntimeError(f"Herdr app 配置冲突，保留外来链接：{path}")
    if path.is_file():
        return "local"
    if path.exists():
        raise RuntimeError(f"Herdr app 配置冲突，目标不是普通文件：{path}")
    return "missing"


def read_object(path):
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise RuntimeError(f"无法解析 Herdr app JSON：{path}") from error
    if not isinstance(document, dict):
        raise RuntimeError(f"Herdr app 配置必须是 JSON 对象：{path}")
    return document


def plan(repository, home):
    stow = repository / "config" / APP
    archive = repository / "archive/herdr-app"
    targets = home / APP
    changes = []

    for name in LINKS:
        path, source = targets / name, stow / name
        require_directory(path.parent, home)
        if not source.is_file():
            raise RuntimeError(f"缺少 Herdr app Stow 配置：{source}")
        if target_kind(path, source) != "managed":
            changes.append((path, source))

    for name in ("settings.json", "programs.json"):
        path = targets / name
        kind = target_kind(path, stow / name)
        template = read_object(repository / "templates" / f"herdr-{name}")
        if kind == "local":
            current = read_object(path)
        elif kind == "managed":
            fallback = archive / name if name == "settings.json" else repository / "templates/herdr-programs.json"
            current = read_object(path if path.exists() else fallback)
        else:
            current = {}

        if name == "settings.json":
            merged = {**current, "theme": template["theme"]}
        else:
            programs = current.get("programs", {})
            if not isinstance(programs, dict):
                raise RuntimeError(f"Herdr app 的 programs 必须是 JSON 对象：{path}")
            merged = {**current, "programs": {**programs, "klaude": template["programs"]["klaude"]}}
        if kind != "local" or current != merged:
            changes.append((path, (json.dumps(merged, ensure_ascii=False, indent=2) + "\n").encode("utf-8")))

    for name in LEGACY_FILES:
        path = targets / name
        if path.is_symlink() and points_to(path, stow / name):
            require_directory(path.parent, home)
            changes.append((path, (archive / name).read_bytes()))

    backups = [path for path, _ in changes if path.is_symlink() or path.exists()]
    if backups:
        require_directory(home / BACKUPS, home)
    return changes, backups


def check(repository, home):
    changes, _ = plan(repository, home)
    return not changes


def apply(repository, home):
    changes, originals = plan(repository, home)
    if originals:
        backups = home / BACKUPS
        backups.mkdir(parents=True, exist_ok=True)
        backup = Path(tempfile.mkdtemp(prefix="herdr-default-layout-", dir=backups))
        print(f"Herdr app 原配置备份：{backup}", flush=True)
        for path in originals:
            saved = backup / path.relative_to(home)
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, saved, follow_symlinks=False)

    for path, content in changes:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as temporary:
            staged = Path(temporary) / path.name
            if isinstance(content, Path):
                staged.symlink_to(os.path.relpath(content.resolve(), path.parent.resolve()))
            else:
                staged.write_bytes(content)
                if not path.is_symlink() and path.is_file():
                    shutil.copymode(path, staged)
                else:
                    staged.chmod(0o600)
            staged.replace(path)