"""Stop managing Claude Code without changing personal files or shared skills."""

import json
import os
from pathlib import Path
import shutil
import tempfile

DESCRIPTION = '停止管理 Claude Code，保留本机状态栏副本并备份受管技能链接'


def links(repository, home):
    root = home / '.claude'
    if root.is_symlink():
        return
    statusline = root / 'statusline.sh'
    if statusline.is_symlink() and os.path.abspath(root / statusline.readlink()) == str(repository / 'claude/.claude/statusline.sh'):
        yield statusline
    if (root / 'skills').is_symlink():
        return
    config = json.loads((repository / 'Skillfile.json').read_text())
    state = os.environ.get('XDG_STATE_HOME')
    lock = Path(state) / 'skills/.skill-lock.json' if state else home / '.agents/.skill-lock.json'
    records = json.loads(lock.read_text()).get('skills', {}) if lock.is_file() else {}
    for group in [config, *config.get('sources', [])]:
        for name in group['enabled']:
            record = records.get(name, {})
            if (record.get('sourceBaseUrl') or record.get('source')) != group['repository']:
                continue
            path = root / 'skills' / name
            if path.is_symlink() and os.path.abspath(path.parent / path.readlink()) == str(home / '.agents/skills' / name):
                yield path


def check(repository, home):
    return not any(links(repository, home))


def apply(repository, home):
    paths = list(links(repository, home))
    if not paths:
        return
    backups = home / '.local/state/dotfiles/backups'
    backups.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='claude-', dir=backups))
    for path in paths:
        path.rename(directory / path.name)
        if path.name == 'statusline.sh':
            shutil.copy2(repository / 'archive/claude/statusline.sh', path)
