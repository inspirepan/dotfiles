import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('rex_config', ROOT / 'updates/20270101-003-rex-config.py')
step = importlib.util.module_from_spec(spec)
spec.loader.exec_module(step)


class RexConfigTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        base = Path(temporary.name)
        self.repo = base / 'repo'
        self.home = base / 'home'
        self.source = self.repo / 'config/.config/rex/init.lua'
        self.target = self.home / '.config/rex/init.lua'
        self.backups = self.home / '.local/state/dotfiles/backups'
        self.source.parent.mkdir(parents=True)
        self.source.write_bytes(b'-- Shared Rex config\n')
        self.target.parent.mkdir(parents=True)

    def test_identical_file_is_backed_up_and_replaced_with_link(self):
        original = self.source.read_bytes()
        self.target.write_bytes(original)

        step.apply(self.repo, self.home)

        self.assertTrue(self.target.is_symlink())
        self.assertEqual(self.target.resolve(), self.source.resolve())
        backup, = self.backups.glob('*/**/init.lua')
        self.assertFalse(backup.is_symlink())
        self.assertEqual(backup.read_bytes(), original)

    def test_different_personal_file_is_preserved(self):
        original = b'-- Personal Rex config\n'
        self.target.write_bytes(original)

        with self.assertRaises(RuntimeError):
            step.apply(self.repo, self.home)

        self.assertFalse(self.target.is_symlink())
        self.assertEqual(self.target.read_bytes(), original)
        self.assertFalse(self.backups.exists())

    def test_external_link_is_preserved_even_if_contents_match(self):
        external = self.home / 'personal-init.lua'
        original = self.source.read_bytes()
        external.write_bytes(original)
        link = Path('../../personal-init.lua')
        self.target.symlink_to(link)

        with self.assertRaises(RuntimeError):
            step.apply(self.repo, self.home)

        self.assertTrue(self.target.is_symlink())
        self.assertEqual(self.target.readlink(), link)
        self.assertEqual(external.read_bytes(), original)
        self.assertFalse(self.backups.exists())