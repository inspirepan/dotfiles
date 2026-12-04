"""Install Tinycast and merge the shared window shortcuts into its settings file."""

import json
from pathlib import Path
import platform
import plistlib
import subprocess
import tempfile

DESCRIPTION = "在兼容设备安装 Tinycast 并同步窗口快捷键"
SETTINGS = Path(".config/tinycast/settings.json")
PREFERENCES = Path("Library/Preferences/com.abueammar.tinycast.plist")


def supported():
    return platform.machine() == "arm64" and int(platform.mac_ver()[0].split(".")[0] or "0") >= 26


def installed():
    try:
        return subprocess.run(
            ["brew", "list", "--cask", "tinycast"], capture_output=True, check=False
        ).returncode == 0
    except FileNotFoundError:
        return False


def merge_settings(repository, home):
    path = home / SETTINGS
    if path.is_symlink() or path.resolve().is_relative_to(repository.resolve()):
        raise ValueError(f"Tinycast 会回写设置，请先将 {path} 改为本机普通文件")
    try:
        current = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except json.JSONDecodeError as error:
        raise ValueError(f"无法解析 Tinycast 设置：{path}") from error
    if not isinstance(current, dict):
        raise ValueError(f"Tinycast 设置必须为 JSON 对象：{path}")
    window = current.get("windowManagement", {})
    shortcuts = window.get("shortcuts", {}) if isinstance(window, dict) else None
    if not isinstance(shortcuts, dict):
        raise ValueError(f"Tinycast 窗口设置和快捷键必须为 JSON 对象：{path}")

    template = repository / "templates/tinycast-settings.json"
    desired = json.loads(template.read_text(encoding="utf-8"))["windowManagement"]
    managed = desired["shortcuts"]
    preferences = home / PREFERENCES
    if preferences.exists():
        with preferences.open("rb") as stream:
            prefix = "hotkey.windowCommand."
            local = {key.removeprefix(prefix) for key in plistlib.load(stream) if key.startswith(prefix)}
        missing = sorted(action for action in local - managed.keys() if not shortcuts.get(action))
        if missing:
            raise ValueError(f"同步文件缺少本机窗口键位（{', '.join(missing)}）；请先从 Tinycast 导出当前设置")

    for action, key in shortcuts.items():
        if action not in managed and key in managed.values():
            raise ValueError(f"Tinycast 快捷键 {key} 已绑定 {action}；请先在 Tinycast 中更换该键位")

    merged = {
        **current,
        "windowManagement": {
            **window,
            "enabled": desired["enabled"],
            "shortcuts": {**shortcuts, **managed},
        },
    }
    return current, merged


def check(repository, home):
    if not supported():
        return True
    current, merged = merge_settings(repository, home)
    return current == merged and installed()


def apply(repository, home):
    if not supported():
        return
    path = home / SETTINGS
    current, merged = merge_settings(repository, home)
    if not installed():
        subprocess.run(["brew", "install", "--cask", "--adopt", "tinycast"], check=True)
    if current != merged:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as stream:
            json.dump(merged, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        Path(stream.name).replace(path)