"""Detach Herdr files from Stow, preserving the previous local configuration."""

import os
import shutil
import tempfile
from pathlib import Path

DESCRIPTION = '停止同步 Herdr，把受管链接转为本机副本'
RETIRES = ('20261205-001-herdr-default-layout',)


def links(repository, home):
    archive = repository / 'archive/herdr-app'
    for source in archive.rglob('*'):
        relative = Path('.config/herdr-app') / source.relative_to(archive)
        path = home / relative
        if source.is_file() and path.is_symlink() and os.path.abspath(path.parent / path.readlink()) == str(repository / 'config' / relative):
            yield path, source


def check(repository, home):
    return not any(links(repository, home))


def apply(repository, home):
    for path, source in links(repository, home):
        with tempfile.TemporaryDirectory(dir=path.parent) as temporary:
            replacement = Path(temporary) / path.name
            shutil.copy2(source, replacement)
            replacement.replace(path)
