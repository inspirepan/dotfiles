import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class InitializationTests(unittest.TestCase):
    def test_new_device_initializes_all_sources_then_updates_without_installing_again(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            repo, home = base / 'repo', base / 'home'
            repo.mkdir()
            home.mkdir()
            for directory in ['scripts', 'templates', 'updates']:
                shutil.copytree(ROOT / directory, repo / directory, ignore=shutil.ignore_patterns('__pycache__'))
            shutil.copyfile(ROOT / 'Skillfile.json', repo / 'Skillfile.json')
            for package in ['zsh', 'git', 'config', 'ssh', 'claude', 'codex', 'gemini', 'klaude']:
                (repo / package).mkdir()
            shutil.copytree(ROOT / 'config/.config/herdr-app', repo / 'config/.config/herdr-app')
            shutil.copytree(ROOT / 'zsh/.config', repo / 'zsh/.config')
            rex_source = repo / 'config/.config/rex/init.lua'
            rex_source.parent.mkdir(parents=True)
            shutil.copyfile(ROOT / 'config/.config/rex/init.lua', rex_source)
            layout = home / '.config/herdr-app/layouts/main.json'
            layout.parent.mkdir(parents=True)
            layout.write_text('{"children":[{"content":{"mod":"sheet-tabs"}}]}')
            original_layout = layout.read_bytes()
            karabiner = repo / 'config/.config/karabiner/karabiner.json'
            karabiner.parent.mkdir(parents=True)
            shutil.copyfile(ROOT / 'config/.config/karabiner/karabiner.json', karabiner)
            codex = repo / 'codex/.codex/AGENTS.md'
            codex.parent.mkdir()
            shutil.copyfile(ROOT / 'codex/.codex/AGENTS.md', codex, follow_symlinks=False)
            self.assertFalse(codex.is_symlink())
            gemini_root = repo / 'gemini/.gemini/AGENTS.md'
            gemini_root.parent.mkdir()
            shutil.copyfile(ROOT / 'gemini/.gemini/AGENTS.md', gemini_root, follow_symlinks=False)
            gemini_config = repo / 'gemini/.gemini/config/AGENTS.md'
            gemini_config.parent.mkdir()
            shutil.copyfile(ROOT / 'gemini/.gemini/config/AGENTS.md', gemini_config, follow_symlinks=False)
            for entry in (gemini_root, gemini_config):
                self.assertTrue(entry.is_symlink())
                self.assertTrue(entry.samefile(codex))
            gemini_rule = repo / 'gemini/.gemini/config/rules/lark-whiteboard-style.md'
            gemini_rule.parent.mkdir()
            gemini_rule.write_text('whiteboard rules')
            runner = load(repo / 'scripts/dotfiles.py', 'initialization_runner')
            installer = load(repo / 'scripts/install-skills.py', 'initialization_installer')
            config = installer.load_config(repo)
            sources = installer.sources(config)
            by_repository = {s['repository']: s for s in sources}
            names = {name for source in sources for name in source['enabled']}
            self.assertEqual(len(config['enabled']), 10)
            self.assertIn('commit', config['enabled'])
            self.assertIn('prompt-engineering', config['enabled'])
            self.assertEqual(len(names), 46)
            self.assertEqual(set(by_repository['backnotprop/pstack']['enabled']), {
                'principle-boundary-discipline',
                'principle-explain-the-number',
                'principle-fix-root-causes',
                'principle-make-operations-idempotent',
                'principle-prove-it-works',
                'principle-test-behavior-not-implementation',
                'principle-type-system-discipline',
            })
            calls = []
            brew_installed = set()
            brew_installs = []
            original_run = subprocess.run
            def run(command, **kwargs):
                if Path(command[0]).name == 'rex':
                    return subprocess.CompletedProcess(command, 0, stdout='{"entry": {"status": "already installed"}}')
                if command[0] == 'brew':
                    cask = command[-1]
                    self.assertIn(cask, {'codexbar', 'tinycast'})
                    if command == ['brew', 'list', '--cask', cask]:
                        return subprocess.CompletedProcess(command, 0 if cask in brew_installed else 1)
                    options = ['--adopt'] if cask == 'tinycast' else []
                    self.assertEqual(command, ['brew', 'install', '--cask', *options, cask])
                    brew_installs.append(cask)
                    brew_installed.add(cask)
                    return subprocess.CompletedProcess(command, 0)
                if command[0].endswith('setup-skills.sh'):
                    return subprocess.CompletedProcess(command, installer.install(repo, home, update='--update' in command))
                if command[0] != 'npx':
                    return original_run(command, **kwargs)
                self.assertEqual(command[3], 'add')
                self.assertEqual(command[2], 'skills@latest')
                source = by_repository[command[4]]
                calls.append(source['repository'])
                lock = home / '.agents/.skill-lock.json'
                records = json.loads(lock.read_text()) if lock.exists() else {'skills': {}}
                selected = command[command.index('--skill') + 1:command.index('--yes', 2)]
                self.assertEqual(selected, source['enabled'])
                self.assertNotIn('--all', command)
                self.assertNotIn('*', command)
                for name in selected:
                    target = home / '.agents/skills' / name
                    target.mkdir(parents=True)
                    (target / 'SKILL.md').write_text('installed')
                    client = home / '.claude/skills' / name
                    client.parent.mkdir(parents=True, exist_ok=True)
                    client.symlink_to(target)
                    if source['repository'] == installer.LARK_SOURCE:
                        self.assertNotIn('--json', command)
                        records['skills'][name] = {
                            'source': 'open.feishu.cn', 'sourceType': 'well-known',
                            'sourceBaseUrl': source['repository'],
                            'sourceUrl': f"{source['repository']}/.well-known/agent-skills/{name}.tar.gz",
                        }
                    else:
                        self.assertIn('--json', command)
                        records['skills'][name] = {'source': source['repository']}
                lock.write_text(json.dumps(records))
                return subprocess.CompletedProcess(command, 0, stdout='', stderr='')
            with (
                patch.dict(os.environ, {'HOME': str(home), 'PATH': os.environ['PATH'], 'XDG_STATE_HOME': '', 'CLAUDE_CONFIG_DIR': str(home / '.claude')}, clear=True),
                patch.object(subprocess, 'run', side_effect=run),
                patch('platform.machine', return_value='arm64'),
                patch('platform.mac_ver', return_value=('26.0', ('', '', ''), 'arm64')),
            ):
                runner.execute(repo, home, 'init')
                rex_target = home / '.config/rex/init.lua'
                self.assertTrue(rex_target.is_symlink())
                self.assertEqual(rex_target.resolve(), rex_source.resolve())
                installed_count = len(calls)
                backups = sorted((home / '.local/state/dotfiles/backups').glob('*'))
                tinycast = home / '.config/tinycast/settings.json'
                managed = json.loads((repo / 'templates/tinycast-settings.json').read_text())
                self.assertFalse(tinycast.is_symlink())
                self.assertEqual(json.loads(tinycast.read_text()), managed)
                runner.execute(repo, home, 'update')
                self.assertEqual(len(calls), installed_count)
                self.assertCountEqual(brew_installs, ['codexbar', 'tinycast'])
                self.assertEqual(sorted((home / '.local/state/dotfiles/backups').glob('*')), backups)
            self.assertEqual(layout.read_bytes(), original_layout)
            self.assertFalse(layout.with_name('klaude.json').exists())
            state = json.loads((home / '.local/state/dotfiles/updates.json').read_text())
            self.assertTrue(state['initialized'])
            components = json.loads((repo / 'updates/components.json').read_text())
            herdr_update = '20261205-001-herdr-default-layout'
            retired = {name for name, kind in components.items() if kind == 'herdr' and name < '20261103'}
            self.assertIn(herdr_update, state['completed'])
            self.assertTrue(retired.isdisjoint(state['completed']))
            self.assertEqual(set(calls), {s['repository'] for s in sources})
            self.assertEqual({p.name for p in (home / '.agents/skills').iterdir()}, names)
            self.assertFalse(os.path.lexists(home / '.claude/CLAUDE.md'))
            for relative in ('.codex/AGENTS.md', '.gemini/AGENTS.md', '.gemini/config/AGENTS.md'):
                entry = home / relative
                self.assertTrue(entry.is_symlink())
                self.assertTrue(entry.samefile(codex))
            self.assertTrue((home / '.gemini/config/skills').is_symlink())
            self.assertTrue((home / '.gemini/config/skills').samefile(home / '.agents/skills'))
            self.assertTrue((home / '.gemini/config/rules/lark-whiteboard-style.md').samefile(gemini_rule))
            program = home / '.config/herdr-app/programs.json'
            self.assertFalse(program.is_symlink())
            self.assertEqual(json.loads(program.read_text())['programs']['klaude']['run'], ['klaude'])


if __name__ == '__main__':
    unittest.main()
