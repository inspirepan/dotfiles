"""Remove only the known Otty startup blocks from local zsh files."""

from pathlib import Path
import runpy
import shutil
import tempfile

DESCRIPTION = '备份本机 .zshrc 并移除已知 Otty 启动项'
LEGACY = runpy.run_path(str(Path(__file__).with_name('20270101-004-zsh-core.py')))['LEGACY_OTTY'].lstrip()
INSTALLER = '''# >>> otty shell integration >>>
# Added by Otty — toggle in Settings > Shell > Shell Integration.
# Inert unless launched by Otty (it sets $OTTY_SHELL_INTEGRATION).
if [ -n "$OTTY_SHELL_INTEGRATION" ] && [ -r "$OTTY_SHELL_INTEGRATION/otty-integration.zsh" ]; then
  . "$OTTY_SHELL_INTEGRATION/otty-integration.zsh"
fi
# <<< otty shell integration <<<
'''


def cleanup(path):
    if path.is_symlink() or not path.is_file():
        return None
    original = path.read_bytes()
    content = b'\n' + original
    for block in (LEGACY, INSTALLER):
        content = content.replace(b'\n' + block.encode(), b'\n')
    if content[1:] != original:
        return content[1:]
    return None


def check(repository, home):
    return cleanup(home / '.zshrc') is None


def apply(repository, home):
    path = home / '.zshrc'
    updated = cleanup(path)
    if updated is None:
        return
    root = home / '.local/state/dotfiles/backups'
    root.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix='otty-zshrc-', dir=root))
    shutil.copy2(path, backup / path.name)
    path.write_bytes(updated)
