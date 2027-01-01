"""Link Rex's Lua configuration without taking over personal changes."""

import os
from pathlib import Path
import tempfile

DESCRIPTION = '备份并链接 Rex 快捷键配置'
CONFIG = Path('.config/rex/init.lua')


def check(repository, home):
    path = home / CONFIG
    source = repository / 'config' / CONFIG
    return source.is_file() and path.is_symlink() and path.resolve() == source.resolve()


def apply(repository, home):
    if check(repository, home):
        return
    path = home / CONFIG
    source = repository / 'config' / CONFIG
    content = source.read_bytes()
    if os.path.lexists(path):
        if path.is_symlink() or not path.is_file() or path.read_bytes() != content:
            raise RuntimeError(f'请先比较并合并 Rex 个人配置，原文件已保留：{path}')
        backups = home / '.local/state/dotfiles/backups'
        backups.mkdir(parents=True, exist_ok=True)
        directory = Path(tempfile.mkdtemp(prefix='rex-', dir=backups))
        path.rename(directory / path.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.symlink_to(os.path.relpath(source, path.parent))
