# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Export and restore portable Rex workspace preferences."""

import argparse
import json
import math
from pathlib import Path
import plistlib
import subprocess
import tempfile

DOMAIN = 'com.superlogical.rex'
SNAPSHOT = Path(__file__).resolve().parents[1] / 'templates/rex-preferences.json'
FIELDS = set('''
activityGrouping animationStyle appIcon appearance cursorShadersEnabled customThemes
 darkThemeID hiddenChromeButtons hiddenPaneButtons inactivePaneContentOpacity
 inactivePaneSurfaceOpacity interfaceStyle lightThemeID paneDensity
 playsProgramActivitySounds prefersSampledPaneRim shellIconTheme showsActivePaneBorder
 sidebarCollapsed sidebarPosition sidebarShowsActivity sidebarShowsNavigation
 sidebarShowsOnlyOnlineHosts sidebarWidth tabBarEdge tabIconColorMode tabIconCount
 tabIconTintMode tabStyle tabsFillAvailableSpace terminalCopyOnSelect terminalCursorStyle
 terminalCursorStyleForced terminalFontName terminalFontPointSize terminalFontSmoothing
 terminalImproveTextContrast terminalSmoothScrolling terminalUseThemePalette
 terminalUsesDisplayP3 tintsPanesWithProgramBackground toolbarBehavior usesPaneGlass
'''.split())


def read_preferences():
    raw = subprocess.check_output(['defaults', 'export', DOMAIN, '-'])
    prefs = plistlib.loads(raw)
    result = {k: prefs['Workspace.' + k] for k in FIELDS if 'Workspace.' + k in prefs}
    if 'customThemes' in result:
        result['customThemes'] = json.loads(result['customThemes'])
    if not result:
        raise SystemExit('请先启动 Rex 完成初始化。')
    return result


def save(path, prefs):
    path.write_text(json.dumps(prefs, ensure_ascii=False, sort_keys=True, indent=2) + '\n')
    print(path)


def arguments(key, value):
    if key == 'customThemes':
        return ['-data', json.dumps(value, separators=(',', ':')).encode().hex()]
    if isinstance(value, list):
        return ['-array', *value]
    flag = {bool: '-bool', str: '-string', float: '-float', int: '-int'}[type(value)]
    return [flag, str(value)]


def matches(actual, expected):
    # defaults writes single-precision floats.
    if isinstance(actual, float) and isinstance(expected, float):
        return math.isclose(actual, expected, rel_tol=1e-6)
    return actual == expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['export', 'restore', 'check'])
    args = parser.parse_args()
    current = read_preferences()
    if args.action == 'export':
        save(SNAPSHOT, current)
        return
    wanted = json.loads(SNAPSHOT.read_text())
    if wanted.keys() - FIELDS:
        raise SystemExit('快照中包含未管理的字段。')
    if 'customThemes' in wanted:
        ids = {theme['id'] for theme in wanted['customThemes']}
        wanted['customThemes'].extend(t for t in current.get('customThemes', []) if t['id'] not in ids)
    changes = {k: v for k, v in wanted.items() if not matches(current.get(k), v)}
    if not changes:
        print('Rex 桌面偏好一致。')
        return
    if args.action == 'check':
        raise SystemExit('Rex 桌面偏好差异：' + ', '.join(changes))
    if subprocess.run(['pgrep', '-x', 'Rex'], stdout=subprocess.DEVNULL).returncode == 0:
        raise SystemExit('请先退出 Rex，在其他终端执行恢复。')
    root = Path.home() / '.local/state/dotfiles/backups'
    root.mkdir(parents=True, exist_ok=True)
    save(Path(tempfile.mkdtemp(prefix='rex-', dir=root)) / SNAPSHOT.name, current)
    for key, value in changes.items():
        subprocess.run(['defaults', 'write', DOMAIN, 'Workspace.' + key, *arguments(key, value)], check=True)
    restored = read_preferences()
    if any(not matches(restored.get(k), v) for k, v in wanted.items()):
        raise SystemExit('恢复后仍有差异，请运行 check。')


if __name__ == '__main__':
    main()
