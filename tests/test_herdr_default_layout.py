from contextlib import redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
STEP = '20261205-001-herdr-default-layout'
CLI_CLEANUP = '20261103-001-remove-herdr-config'
CONFIG = '.config/herdr-app'
LINKS = ('keys.json', 'themes/blue-light.json', 'themes/blue-light-dark.json')
THEME = {'light': 'blue-light', 'dark': 'blue-light-dark'}
KLAUDE = {'name': 'Klaude', 'icon': 'icons/agent.svg', 'tint': True, 'run': ['klaude']}

spec = importlib.util.spec_from_file_location('dotfiles', ROOT / 'scripts/dotfiles.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class HerdrDefaultLayoutTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.repo = self.root / 'repo'
        for name in ('config', 'archive/herdr-app', 'templates'):
            shutil.copytree(ROOT / name, self.repo / name, symlinks=True)
        archive = ROOT / 'archive/herdr-app'
        for name in LINKS:
            target = self.repo / 'config' / CONFIG / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(archive / name, target)
        shutil.copy2(archive / 'programs.json', self.repo / 'templates/herdr-programs.json')
        (self.repo / 'templates/herdr-settings.json').write_text(json.dumps({'theme': THEME}))
        updates = self.repo / 'updates'
        updates.mkdir()
        components = json.loads((ROOT / 'updates/components.json').read_text())
        selected = {name: kind for name, kind in components.items() if kind == 'herdr' and name <= STEP}
        (updates / 'components.json').write_text(json.dumps(selected))
        for name in selected:
            shutil.copyfile(ROOT / 'updates' / f'{name}.py', updates / f'{name}.py')

    def run_updates(self, home, mode):
        with redirect_stdout(io.StringIO()) as output, patch.dict(os.environ, {
            'HOME': str(home), 'PATH': '', 'XDG_CONFIG_HOME': str(home / '.config'),
        }):
            runner.execute(self.repo, home, mode, components=['herdr'])
        return output.getvalue()

    def read_json(self, path):
        return json.loads(path.read_text())

    def assert_managed_config(self, herdr):
        for name in LINKS:
            with self.subTest(link=name):
                path = herdr / name
                self.assertTrue(path.is_symlink())
                self.assertEqual(path.resolve(strict=True), (self.repo / 'config' / CONFIG / name).resolve())
        for name in ('settings.json', 'programs.json'):
            self.assertFalse((herdr / name).is_symlink(), name)
        self.assertEqual(self.read_json(herdr / 'settings.json')['theme'], THEME)
        self.assertEqual(self.read_json(herdr / 'programs.json')['programs']['klaude'], KLAUDE)

    def test_first_status_and_update_work_before_launch_and_with_modern_main(self):
        modern_runtime = {
            'layouts/main.json': b'{ "children": [{"content":{"mod":"sheet-tabs"}}] }\n',
            'layouts/.state/main.json': b'{"file":{"children":[]}}\n',
            'shared.json': b'{ "layout": "main", "space.colors": {"local": "blue"} }\n',
        }
        for profile, runtime in (('fresh', {}), ('modern', modern_runtime)):
            with self.subTest(profile=profile):
                home = self.root / profile
                home.mkdir()
                herdr = home / CONFIG
                for name, content in runtime.items():
                    path = herdr / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(content)

                before = set(home.rglob('*'))
                status = self.run_updates(home, 'status')
                self.assertEqual(set(home.rglob('*')), before)
                for name, content in runtime.items():
                    self.assertEqual((herdr / name).read_bytes(), content)
                pending = [
                    line.split(' — ', 1)[0] for line in status.splitlines()
                    if line.startswith(('待执行：', '可登记：'))
                ]
                self.assertEqual(pending, [f'可登记：{CLI_CLEANUP}', f'待执行：{STEP}'], status)

                self.run_updates(home, 'update')
                state = home / '.local/state/dotfiles/updates.json'
                self.assertEqual(set(self.read_json(state)['completed']), {CLI_CLEANUP, STEP})
                self.assert_managed_config(herdr)
                keys = self.read_json(herdr / 'keys.json')
                self.assertEqual(keys['global']['cmd-t'], 'tab.new')
                self.assertEqual(keys['global']['cmd-n'], 'space.new')
                self.assertEqual(keys['terminal']['cmd-k'], 'send:\x0c')
                for name, content in runtime.items():
                    self.assertEqual((herdr / name).read_bytes(), content)
                managed = (*LINKS, 'settings.json', 'programs.json')
                files = {
                    str(path.relative_to(herdr)) for path in herdr.rglob('*')
                    if path.is_symlink() or path.is_file()
                }
                self.assertEqual(files, set(managed) | runtime.keys())

                def config_snapshot():
                    return {
                        name: ((herdr / name).read_bytes(), (herdr / name).lstat().st_mtime_ns)
                        for name in (*managed, *runtime)
                    }

                for name in ('settings.json', 'programs.json'):
                    os.utime(herdr / name, (1_700_000_000, 1_700_000_000))
                before = config_snapshot()
                self.run_updates(home, 'update')
                self.assertEqual(config_snapshot(), before)

    def test_existing_device_retains_history_and_personal_files(self):
        home = self.root / 'existing'
        herdr = home / CONFIG
        state = home / '.local/state/dotfiles/updates.json'
        state.parent.mkdir(parents=True)
        # These hashes were recorded before the legacy steps were retired.
        recorded = {
            '20261030-001-herdr-app': {
                'sha256': '3e43734da7242448ba273149b2646396a5a0340ff4709248066330d718ce5bbf',
                'description': 'Herdr app configuration',
            },
            '20261030-003-personal-herdr-layout': {
                'sha256': '715111f85cd8c9260e321fb62f93a2b482de87c7483cf6cab4b8a937e8f8b4e6',
                'description': 'Personal layout',
            },
        }
        state.write_text(json.dumps({'version': 1, 'completed': recorded}))

        personal = {
            'layouts/klaude.json': b'{ "children": [{"content":{"mod":"klaude-tabs"}}] }\n',
            'shared.json': b'{ "layout": "klaude" }\n',
            'mods/klaude-pane/main.js': b'// Device-local customization\n',
            'themes/personal-day.json': b'{"background":"#ffffff"}\n',
        }
        for name, content in personal.items():
            path = herdr / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        settings = {'zoom': 1.25, 'sounds': {'enabled': False}, 'theme': 'tokyo-night'}
        programs = {
            'local_metadata': {'owner': 'device'},
            'programs': {
                'notes': {'name': 'Notes', 'run': ['notes']},
                'klaude': {'name': 'Old Klaude', 'run': ['old-klaude']},
            },
        }
        (herdr / 'settings.json').write_text(json.dumps(settings))
        (herdr / 'programs.json').write_text(json.dumps(programs))

        personal_theme = herdr / 'themes/tokyo-night-day.json'
        personal_theme.symlink_to('personal-day.json')
        alias = self.root / 'repo-alias'
        alias.symlink_to(self.repo, target_is_directory=True)
        keys = herdr / 'keys.json'
        keys.symlink_to(alias / 'config' / CONFIG / 'keys.json')
        cli = home / '.config/herdr/config.toml'
        cli.parent.mkdir()
        cli.symlink_to(self.repo / 'config/.config/herdr/config.toml')
        legacy = ('mods/klaude-tabs/main.js', 'mods/klaude-tabs/mod.json', 'themes/tokyo-night.json')
        for name in legacy:
            path = herdr / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.symlink_to(os.path.relpath(alias / 'config' / CONFIG / name, path.parent))
            self.assertFalse(path.exists(), f'Expected a dangling legacy link: {path}')

        self.run_updates(home, 'update')

        completed = self.read_json(state)['completed']
        self.assertEqual(set(completed), recorded.keys() | {CLI_CLEANUP, STEP})
        self.assertEqual({name: completed[name] for name in recorded}, recorded)
        self.assert_managed_config(herdr)
        self.assertFalse(cli.is_symlink())
        self.assertTrue(any((home / '.local/state/dotfiles/backups').glob('herdr-cli-config-*/config.toml')))
        self.assertEqual(self.read_json(herdr / 'settings.json'), {**settings, 'theme': THEME})
        self.assertEqual(self.read_json(herdr / 'programs.json'), {
            **programs,
            'programs': {**programs['programs'], 'klaude': KLAUDE},
        })
        self.assertEqual(personal_theme.readlink(), Path('personal-day.json'))
        for name, content in personal.items():
            path = herdr / name
            self.assertFalse(path.is_symlink(), name)
            self.assertEqual(path.read_bytes(), content, name)
        for name in legacy:
            path = herdr / name
            self.assertFalse(path.is_symlink(), name)
            self.assertEqual(path.read_bytes(), (self.repo / 'archive/herdr-app' / name).read_bytes(), name)

    @unittest.skipUnless(shutil.which('stow'), 'GNU Stow is required')
    def test_config_stow_simulation_only_deploys_current_herdr_links(self):
        home = self.root / 'stow-home'
        home.mkdir()
        result = subprocess.run(
            ['stow', '--simulate', '--verbose=1', '--no-folding', '--dir', str(self.repo),
             '--target', str(home), 'config'],
            cwd=self.root, env={**os.environ, 'HOME': str(home)}, capture_output=True, text=True,
        )
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, output)
        links = {
            line.split(' => ', 1)[0].removeprefix('LINK: ') for line in output.splitlines()
            if line.startswith(('LINK: .config/herdr/', f'LINK: {CONFIG}/'))
        }
        self.assertEqual(links, {f'{CONFIG}/{name}' for name in LINKS}, output)
        self.assertEqual(list(home.iterdir()), [])


if __name__ == '__main__':
    unittest.main()