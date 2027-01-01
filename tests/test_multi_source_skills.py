import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('installer_multi', ROOT / 'scripts/install-skills.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class MultiSourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.repo = self.home / 'repo'
        self.repo.mkdir()
        self.config = {'version': 1, 'repository': 'own/skills', 'enabled': ['own-skill'], 'sources': [{'repository': 'third/skills', 'enabled': ['external']}]}
        self.lock = self.home / '.agents/.skill-lock.json'
        env = patch.dict(os.environ, {'XDG_STATE_HOME': '', 'CLAUDE_CONFIG_DIR': str(self.home / '.claude')})
        env.start()
        self.addCleanup(env.stop)
        self.save()

    def save(self):
        (self.repo / 'Skillfile.json').write_text(json.dumps(self.config))

    def installed(self, name, source, ref=None):
        target = self.home / '.agents/skills' / name
        target.mkdir(parents=True, exist_ok=True)
        (target / 'SKILL.md').write_text('installed')
        records = json.loads(self.lock.read_text()) if self.lock.exists() else {'skills': {}}
        records['skills'][name] = {'source': source, 'ref': ref}
        self.lock.write_text(json.dumps(records))

    def test_each_source_uses_latest_cli_without_pinned_ref(self):
        calls = []
        def cli_run(command, **kwargs):
            source = next(s for s in installer.sources(self.config) if s['repository'] == command[4])
            self.assertEqual(command[:4], ['npx', '--yes', 'skills@latest', 'add'])
            self.assertEqual(command[5:9], ['--global', '--agent', 'codex', '--skill'])
            selected = command[command.index('--skill')+1:-2]
            self.assertEqual(selected, source['enabled'])
            calls.append(source['repository'])
            for name in selected:
                self.installed(name, source['repository'])
            return type('Result', (), {'returncode': 0})()
        with patch.object(installer.subprocess, 'run', side_effect=cli_run), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(installer.install(self.repo, self.home), 0)
        self.assertEqual(calls, ['own/skills', 'third/skills'])
        with patch.object(installer.subprocess, 'run') as run, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(installer.install(self.repo, self.home), 0)
        run.assert_not_called()
        with patch.object(installer.subprocess, 'run', side_effect=cli_run), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(installer.install(self.repo, self.home, update=True), 0)
        self.assertEqual(calls, ['own/skills', 'third/skills'] * 2)
        self.assertFalse((self.home / '.claude').exists())

    def test_sha_ref_migrates_but_check_is_read_only(self):
        self.installed('own-skill', 'own/skills', 'a'*40)
        self.installed('external', 'third/skills')
        self.assertEqual(installer.plan(self.repo, self.home)[1:], (['own-skill'], []))
        before = self.lock.read_bytes()
        with patch.object(installer.subprocess, 'run') as run, contextlib.redirect_stdout(io.StringIO()):
            installer.install(self.repo, self.home, check=True, update=True)
        run.assert_not_called()
        self.assertEqual(self.lock.read_bytes(), before)
        def cli_run(command, **kwargs):
            self.assertEqual(command[4], 'own/skills')
            self.assertEqual(command[command.index('--skill')+1:-2], ['own-skill'])
            self.installed('own-skill', 'own/skills')
            return type('Result', (), {'returncode': 0})()
        with patch.object(installer.subprocess, 'run', side_effect=cli_run), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(installer.install(self.repo, self.home), 0)
        self.assertEqual(installer.plan(self.repo, self.home)[1:], ([], []))

    def test_only_declared_origin_can_migrate(self):
        self.installed('own-skill', 'own/skills')
        self.installed('external', 'old/source')
        self.assertEqual(installer.plan(self.repo, self.home)[2], ['external'])
        self.config['sources'][0]['replaces'] = ['old/source']
        self.save()
        _, pending, conflicts = installer.plan(self.repo, self.home)
        self.assertEqual(pending, ['external'])
        self.assertEqual(conflicts, [])

    def test_same_ref_does_not_hide_source_change(self):
        self.config['sources'][0]['replaces'] = ['old/source']
        self.save()
        self.installed('own-skill', 'own/skills', 'main')
        self.installed('external', 'old/source', 'main')
        self.assertEqual(installer.plan(self.repo, self.home)[1], ['external'])

    def test_duplicate_name_rejected_before_install(self):
        self.config['sources'][0]['enabled'] = ['own-skill']
        self.save()
        with self.assertRaisesRegex(ValueError, '只能启用一个来源'):
            installer.plan(self.repo, self.home)

    def test_personal_external_is_preserved_while_other_source_installs(self):
        target = self.home / '.agents/skills/external'
        target.mkdir(parents=True)
        (target / 'SKILL.md').write_text('personal')
        def run(command, **kwargs):
            self.assertIn('own/skills', command[4])
            self.installed('own-skill', 'own/skills')
            return type('Result', (), {'returncode': 0})()
        with patch.object(installer.subprocess, 'run', side_effect=run), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(installer.install(self.repo, self.home, update=True), 2)
        self.assertEqual((target / 'SKILL.md').read_text(), 'personal')

    def test_legacy_shared_commit_links_migrate_without_touching_claude(self):
        self.config = {'version': 1, 'repository': 'inspirepan/agent-skills', 'enabled': ['commit']}
        self.save()
        canonical = self.home / '.agents/skills/commit'
        client = self.home / '.claude/skills/commit'
        canonical.parent.mkdir(parents=True)
        client.parent.mkdir(parents=True)
        target = self.repo / 'skills/commit'
        for has_content in (True, False):
            with self.subTest(has_content=has_content):
                if has_content:
                    target.mkdir(parents=True)
                    (target / 'SKILL.md').write_text('original')
                canonical.symlink_to(target)
                client.symlink_to(canonical)
                self.assertEqual(installer.plan(self.repo, self.home)[1:], (['commit'], []))
                backups = self.home / '.local/state/dotfiles/backups'
                before = set(backups.iterdir()) if backups.exists() else set()
                lock_before = self.lock.read_bytes() if self.lock.exists() else None
                with patch.object(installer.subprocess, 'run') as run, contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(installer.install(self.repo, self.home, check=True), 0)
                run.assert_not_called()
                self.assertTrue(canonical.is_symlink())
                self.assertEqual(client.readlink(), canonical)
                self.assertEqual(set(backups.iterdir()) if backups.exists() else set(), before)
                self.assertEqual(self.lock.read_bytes() if self.lock.exists() else None, lock_before)
                def cli_run(command, **kwargs):
                    self.assertFalse(os.path.lexists(canonical))
                    self.assertEqual(client.readlink(), canonical)
                    self.installed('commit', 'inspirepan/agent-skills')
                    return type('Result', (), {'returncode': 0})()
                output = io.StringIO()
                with patch.object(installer.subprocess, 'run', side_effect=cli_run), contextlib.redirect_stdout(output):
                    self.assertEqual(installer.install(self.repo, self.home), 0)
                backup, = set(backups.iterdir()) - before
                self.assertIn(str(backup), output.getvalue())
                self.assertEqual(os.readlink(backup / 'shared-link'), str(target))
                self.assertEqual(list(backup.iterdir()), [backup / 'shared-link'])
                self.assertEqual(client.readlink(), canonical)
                self.assertEqual(installer.plan(self.repo, self.home)[1:], ([], []))
                # Reset only the isolated CLI fixture for the next case.
                client.unlink()
                (canonical / 'SKILL.md').unlink()
                canonical.rmdir()
                self.lock.write_text('{"skills": {}}')
                if has_content:
                    self.assertEqual((target / 'SKILL.md').read_text(), 'original')
                    (target / 'SKILL.md').unlink()
                    target.rmdir()

    def test_legacy_commit_exception_does_not_take_over_personal_content(self):
        self.config = {'version': 1, 'repository': 'inspirepan/agent-skills', 'enabled': ['commit']}
        self.save()
        canonical = self.home / '.agents/skills/commit'
        canonical.parent.mkdir(parents=True)
        for case in ['directory', 'other-link', 'foreign-lock', 'other-source']:
            with self.subTest(case=case):
                if case == 'directory':
                    canonical.mkdir()
                else:
                    canonical.symlink_to(self.home / 'elsewhere' if case == 'other-link' else self.repo / 'skills/commit')
                if case == 'foreign-lock':
                    self.lock.write_text('{"skills": {"commit": {"source": "someone/else"}}}')
                self.config['repository'] = 'someone/else' if case == 'other-source' else 'inspirepan/agent-skills'
                self.save()
                with patch.object(installer.subprocess, 'run') as run, contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(installer.install(self.repo, self.home, update=True), 2)
                run.assert_not_called()
                self.assertTrue(os.path.lexists(canonical))
                self.assertFalse((self.home / '.local').exists())
                if canonical.is_symlink():
                    canonical.unlink()
                else:
                    canonical.rmdir()
                self.lock.write_text('{"skills": {}}')

    def test_independent_claude_content_is_ignored_and_preserved(self):
        client = self.home / '.claude/skills/own-skill'
        client.mkdir(parents=True)
        (client / 'SKILL.md').write_text('personal')
        self.installed('own-skill', 'own/skills')
        self.installed('external', 'third/skills')
        self.assertEqual(installer.plan(self.repo, self.home)[1:], ([], []))

        def cli_run(command, **kwargs):
            self.assertEqual(command[5:9], ['--global', '--agent', 'codex', '--skill'])
            return type('Result', (), {'returncode': 0})()

        with patch.object(installer.subprocess, 'run', side_effect=cli_run) as run, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(installer.install(self.repo, self.home, update=True), 0)
        self.assertEqual(run.call_count, 2)
        self.assertEqual((client / 'SKILL.md').read_text(), 'personal')

    def test_owned_lock_does_not_allow_replacing_shared_regular_file(self):
        self.installed('external', 'third/skills')
        target = self.home / '.agents/skills/own-skill'
        target.write_text('personal')
        records = json.loads(self.lock.read_text())
        records['skills']['own-skill'] = {'source': 'own/skills'}
        self.lock.write_text(json.dumps(records))
        self.assertEqual(installer.plan(self.repo, self.home)[1:], ([], ['own-skill']))
        with patch.object(installer.subprocess, 'run') as run, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(installer.install(self.repo, self.home), 2)
        run.assert_not_called()
        self.assertEqual(target.read_text(), 'personal')


if __name__ == '__main__':
    unittest.main()
