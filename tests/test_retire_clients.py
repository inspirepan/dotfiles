import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class RetireClientsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()

    def link(self, name, target):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(os.path.relpath(target, path.parent))
        return path

    def migrate(self, name):
        step = runpy.run_path(str(ROOT / 'updates' / name))
        self.assertFalse(step['check'](ROOT, self.home))
        step['apply'](ROOT, self.home)
        self.assertTrue(step['check'](ROOT, self.home))
        step['apply'](ROOT, self.home)

    def test_herdr_detaches_managed_links_only(self):
        relative = '.config/herdr-app/keys.json'
        keys = self.link(relative, ROOT / 'config' / relative)
        personal = self.link('.config/herdr-app/themes/blue-light.json', self.home / 'personal')
        self.migrate('20270101-005-retire-herdr.py')
        self.assertFalse(keys.is_symlink())
        self.assertEqual(keys.read_bytes(), (ROOT / 'archive/herdr-app/keys.json').read_bytes())
        self.assertTrue(personal.is_symlink())
        self.assertFalse((keys.parent / 'settings.json').exists())

    @patch.dict(os.environ, {'XDG_STATE_HOME': ''})
    def test_claude_preserves_unowned_and_personal_skills(self):
        status = self.link('.claude/statusline.sh', ROOT / 'claude/.claude/statusline.sh')
        shared = self.home / '.agents/skills'
        shared.mkdir(parents=True)
        record = {'skills': {'commit': {'source': 'inspirepan/agent-skills'}}}
        (shared.parent / '.skill-lock.json').write_text(json.dumps(record))
        managed = self.link('.claude/skills/commit', shared / 'commit')
        other = self.link('.claude/skills/image-gen', shared / 'image-gen')
        personal = managed.parent / 'personal'
        personal.mkdir()
        self.migrate('20270101-007-retire-claude.py')
        self.assertFalse(status.is_symlink())
        self.assertTrue(status.is_file())
        self.assertFalse(os.path.lexists(managed))
        self.assertTrue(other.is_symlink())
        self.assertTrue(personal.is_dir())
        backup, = (self.home / '.local/state/dotfiles/backups').glob('claude-*/commit')
        self.assertTrue(backup.is_symlink())
