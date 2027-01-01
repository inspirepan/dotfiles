import importlib.util
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("zsh_core", ROOT / "updates/20270101-004-zsh-core.py")
step = importlib.util.module_from_spec(spec)
spec.loader.exec_module(step)


class ZshCoreTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        base = Path(temporary.name).resolve()
        self.repo = base / "repo"
        self.home = base / "home"
        self.source = self.repo / "zsh" / step.CORE
        self.core = self.home / step.CORE
        self.startup = self.home / ".zshrc"
        self.backups = self.home / ".local/state/dotfiles/backups"
        self.home.mkdir()
        self.source.parent.mkdir(parents=True)
        self.source.write_text("# Shared zsh core\n")

    def test_new_home_gets_only_the_shared_loader(self):
        self.assertFalse(step.check(self.repo, self.home))
        self.assertEqual(list(self.home.iterdir()), [])

        step.apply(self.repo, self.home)
        step.apply(self.repo, self.home)

        self.assertTrue(step.check(self.repo, self.home))
        self.assertFalse(self.startup.is_symlink())
        self.assertEqual(self.startup.read_text(), step.LOADER + "\n")
        self.assertEqual(self.core.resolve(), self.source)
        self.assertFalse(self.backups.exists())

    def test_home_reached_through_symlink_still_gets_working_relative_link(self):
        external = tempfile.TemporaryDirectory()
        self.addCleanup(external.cleanup)
        alias = Path(external.name) / "alias"
        alias.symlink_to(self.home, target_is_directory=True)

        runner_spec = importlib.util.spec_from_file_location('dotfiles', ROOT / 'scripts/dotfiles.py')
        runner = importlib.util.module_from_spec(runner_spec)
        runner_spec.loader.exec_module(runner)
        (self.repo / 'updates').mkdir()
        shutil.copy2(step.__file__, self.repo / 'updates')
        runner.execute(self.repo, alias, 'update')

        self.assertTrue(step.check(self.repo, self.home))
        self.assertEqual(self.core.resolve(), self.source)

    def test_dangling_legacy_managed_link_is_backed_up_and_migrated(self):
        target = Path(os.path.relpath(self.repo / "zsh/.zshrc", self.home))
        self.startup.symlink_to(target)
        self.assertFalse(self.startup.exists())

        step.apply(self.repo, self.home)
        step.apply(self.repo, self.home)

        self.assertTrue(step.check(self.repo, self.home))
        self.assertFalse(self.startup.is_symlink())
        self.assertEqual(self.startup.read_text(), step.LOADER + "\n" + step.LEGACY_OTTY)
        backup, = self.backups.glob("zsh-*/.zshrc")
        self.assertEqual(backup.readlink(), target)

    def test_remove_otty_backs_up_both_known_blocks_and_preserves_other_lines(self):
        cleanup = runpy.run_path(str(ROOT / 'updates/20270101-008-remove-otty.py'))
        for block in (step.LEGACY_OTTY.lstrip(), cleanup['INSTALLER']):
            original = step.LOADER + '\n' + block + 'export PERSONAL=1\n'
            self.startup.write_text(original)
            self.assertFalse(cleanup['check'](self.repo, self.home))
            cleanup['apply'](self.repo, self.home)
            self.assertEqual(self.startup.read_text(), step.LOADER + '\nexport PERSONAL=1\n')
            self.assertTrue(cleanup['check'](self.repo, self.home))
            self.assertIn(original, [p.read_text() for p in self.backups.glob('otty-zshrc-*/.zshrc')])

    def test_custom_otty_block_is_not_removed(self):
        cleanup = runpy.run_path(str(ROOT / 'updates/20270101-008-remove-otty.py'))
        personal = cleanup['INSTALLER'].replace('  . ', '  echo ')
        self.startup.write_text(personal)
        cleanup['apply'](self.repo, self.home)
        self.assertEqual(self.startup.read_text(), personal)
        self.assertFalse(self.backups.exists())

    def test_local_loader_and_personal_additions_are_left_untouched(self):
        original = f"{step.LOADER}\n\nalias mine='my-local-tool'\n"
        self.startup.write_text(original)
        stat = self.startup.stat()

        step.apply(self.repo, self.home)

        self.assertTrue(step.check(self.repo, self.home))
        self.assertEqual(self.startup.read_text(), original)
        self.assertEqual(self.startup.stat().st_ino, stat.st_ino)
        self.assertFalse(self.backups.exists())

    def test_unknown_personal_startup_is_left_untouched(self):
        original = "alias mine='my-local-tool'\n"
        self.startup.write_text(original)

        with self.assertRaisesRegex(RuntimeError, "备份并合并"):
            step.apply(self.repo, self.home)

        self.assertEqual(self.startup.read_text(), original)
        self.assertFalse(self.core.parent.exists())
        self.assertFalse(self.backups.exists())

    def test_foreign_startup_link_is_preserved_even_with_valid_loader(self):
        target = self.home / "personal.zsh"
        target.write_text(step.LOADER + "\n")
        self.startup.symlink_to(target)

        with self.assertRaisesRegex(RuntimeError, "备份并合并"):
            step.apply(self.repo, self.home)

        self.assertEqual(self.startup.readlink(), target)
        self.assertEqual(target.read_text(), step.LOADER + "\n")
        self.assertFalse(self.core.parent.exists())

    def test_existing_unmanaged_core_is_left_untouched(self):
        self.core.parent.mkdir(parents=True)
        self.core.write_text("# Personal core\n")

        with self.assertRaisesRegex(RuntimeError, "共享配置路径"):
            step.apply(self.repo, self.home)

        self.assertEqual(self.core.read_text(), "# Personal core\n")
        self.assertFalse(self.startup.exists())

    def test_foreign_config_directory_is_not_populated(self):
        foreign = self.repo.parent / "other-config"
        foreign.mkdir()
        (self.home / ".config").symlink_to(foreign)

        with self.assertRaisesRegex(RuntimeError, "配置目录"):
            step.apply(self.repo, self.home)

        self.assertEqual(list(foreign.iterdir()), [])
        self.assertFalse(self.startup.exists())

    def run_omz_setup(self):
        bin_dir = self.home / "bin"
        bin_dir.mkdir()
        curl = bin_dir / "curl"
        curl.write_text(
            "#!/bin/sh\n"
            "cat <<'INSTALLER'\n"
            'test "$KEEP_ZSHRC" = yes || exit 1\n'
            'test -f "$ZDOTDIR/.zshrc" || test -L "$ZDOTDIR/.zshrc" || exit 1\n'
            'mkdir -p "$ZSH/custom/plugins/zsh-autosuggestions" '
            '"$ZSH/custom/plugins/zsh-syntax-highlighting" "$ZSH/custom/themes"\n'
            "INSTALLER\n"
        )
        curl.chmod(0o755)
        env = {
            "HOME": str(self.home),
            "ZDOTDIR": str(self.home / "other-zdotdir"),
            "PATH": f"{bin_dir}{os.pathsep}{os.defpath}",
        }
        subprocess.run(["bash", ROOT / "scripts/setup-omz.sh"], env=env, check=True, capture_output=True)

    def test_omz_bootstrap_loader_does_not_block_init(self):
        self.run_omz_setup()
        step.apply(self.repo, self.home)

        self.assertTrue(step.check(self.repo, self.home))
        self.assertEqual(self.startup.read_text(), step.LOADER + "\n")
        self.assertFalse(self.backups.exists())

    def test_omz_bootstrap_keeps_unknown_personal_file(self):
        self.startup.write_text("# Personal startup\n")
        self.run_omz_setup()

        self.assertEqual(self.startup.read_text(), "# Personal startup\n")
        self.assertFalse(self.core.exists())