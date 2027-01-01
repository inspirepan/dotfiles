"""Share Codex instructions with Klaude and Gemini."""

import os
import tempfile
from pathlib import Path

DESCRIPTION = "将共享指令迁移到 Codex 的 AGENTS.md"
RETIRES = (
    "20261024-001-shared-agent-instructions",
    "20261113-001-response-style",
    "20261203-001-gemini-shared-instructions",
)


def entries(repository, home):
    return {
        home / '.codex/AGENTS.md': repository / 'codex/.codex/AGENTS.md',
        home / '.gemini/AGENTS.md': repository / 'gemini/.gemini/AGENTS.md',
        home / '.gemini/config/AGENTS.md': repository / 'gemini/.gemini/config/AGENTS.md',
    }


def legacy_link(repository, home):
    path = home / '.claude/CLAUDE.md'
    if path.is_symlink() and os.path.abspath(path.parent / path.readlink()) == str(repository / 'claude/.claude/CLAUDE.md'):
        return path
    return None


def linked(path, source):
    return path.is_symlink() and path.exists() and path.samefile(source)


def check(repository, home):
    source = repository / 'codex/.codex/AGENTS.md'
    return source.is_file() and not legacy_link(repository, home) and all(
        linked(path, source) for path in entries(repository, home)
    )


def backup(path, home):
    root = home / '.local/state/dotfiles/backups'
    root.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='agents-instructions-', dir=root))
    path.rename(directory / path.name)


def apply(repository, home):
    source = repository / 'codex/.codex/AGENTS.md'
    content = source.read_bytes()
    pending = {}
    for path, target in entries(repository, home).items():
        if linked(path, source):
            continue
        if os.path.lexists(path) and not (path.is_file() and path.read_bytes() in (b'', content)):
            raise RuntimeError(f'需要先比较并合并已有指令：{path}；原内容已保留')
        pending[path] = target
    for path, target in pending.items():
        if os.path.lexists(path):
            backup(path, home)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(os.path.relpath(target, path.parent))
    old = legacy_link(repository, home)
    if old:
        backup(old, home)
