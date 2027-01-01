import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "rex_terminal", ROOT / "updates/20270101-006-rex-terminal.py"
)
step = importlib.util.module_from_spec(spec)
spec.loader.exec_module(step)


class RexTerminalTests(unittest.TestCase):
    def test_missing_cli_skips_and_later_update_can_install(self):
        home = Path("/tmp/rex-test-home")
        command = ["/test/rex", "--autostart=false", "terminfo", "setup", "--entry-only", "--json"]
        with patch.object(step.shutil, "which") as which, patch.object(step.subprocess, "run") as run:
            which.return_value = None
            self.assertTrue(step.check(ROOT, home))
            step.apply(ROOT, home)
            run.assert_not_called()

            which.return_value = command[0]
            run.return_value.stdout = '{"entry":{"status":"would install"}}'
            self.assertFalse(step.check(ROOT, home))
            self.assertEqual(run.call_args.args[0], [*command, "--dry-run"])
            self.assertEqual(run.call_args.kwargs["env"]["HOME"], str(home))

            step.apply(ROOT, home)
            self.assertEqual(run.call_args.args[0], command)
            run.return_value.stdout = '{"entry":{"status":"already installed"}}'
            self.assertTrue(step.check(ROOT, home))

    @unittest.skipUnless(shutil.which("ssh"), "OpenSSH unavailable")
    def test_only_rex_term_is_downgraded_and_host_options_still_apply(self):
        raw = (ROOT / "ssh/.ssh/config").read_text()
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            orb = directory / "orb-config"
            orb.write_text("Host orb-test\n  HostName 127.0.0.2\n")
            private = directory / "config.local"
            private.write_text("Host local-test\n  HostName 127.0.0.3\n")
            config = directory / "config"
            config.write_text(
                raw.replace("~/.orbstack/ssh/config", f'"{orb}"')
                .replace("~/.ssh/config.local", f'"{private}"')
            )
            for host, hostname in [("orb-test", "127.0.0.2"), ("local-test", "127.0.0.3")]:
                for term in ("xterm-rex", "xterm-256color", "dumb"):
                    with self.subTest(host=host, term=term):
                        result = subprocess.run(
                            ["ssh", "-T", "-G", "-F", str(config), "-o", "CanonicalizeHostname=no", host],
                            env={**os.environ, "TERM": term},
                            capture_output=True,
                            text=True,
                            check=True,
                        )
                        lines = result.stdout.splitlines()
                        self.assertIn(f"hostname {hostname}", lines)
                        self.assertEqual("setenv TERM=xterm-256color" in lines, term == "xterm-rex")
