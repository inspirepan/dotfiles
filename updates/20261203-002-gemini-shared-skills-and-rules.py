"""Share ~/.agents/skills and global rules with Gemini / Antigravity and T3 Code."""

from pathlib import Path
import os
import shutil
import tempfile

DESCRIPTION = "Gemini / Antigravity 共享 ~/.agents/skills 并同步全局 rules（含 T3 Code）"

RULE_RELATIVE = Path(".gemini/config/rules/lark-whiteboard-style.md")


def shared_skills_dir(home):
    return home / ".agents/skills"


def gemini_skills_link(home):
    return home / ".gemini/config/skills"


def rule_source(repository):
    return repository / "gemini" / RULE_RELATIVE


def rule_target(home):
    return home / RULE_RELATIVE


def t3_antigravity_config_dirs(home):
    root = home / ".t3/userdata/providers/antigravity"
    if not root.is_dir():
        return []
    return [
        entry / "config"
        for entry in sorted(root.iterdir())
        if not entry.name.startswith(".") and (entry / "config").is_dir()
    ]


def _is_same_dir_link(path, target):
    return path.is_symlink() and path.exists() and target.is_dir() and path.samefile(target)


def _is_migrable_skills_dir(skills_dir, shared):
    if skills_dir.is_symlink() or not skills_dir.is_dir():
        return False
    expected_root = Path(os.path.realpath(str(shared)))
    parent_real = Path(os.path.realpath(str(skills_dir)))
    for entry in skills_dir.iterdir():
        if entry.name == ".DS_Store":
            continue
        if not entry.is_symlink():
            return False
        raw = os.readlink(entry)
        base = parent_real if not os.path.isabs(raw) else Path("/")
        resolved = Path(os.path.normpath(os.path.join(str(base), raw)))
        if resolved != expected_root / entry.name and Path(os.path.realpath(str(resolved))) != expected_root / entry.name:
            return False
    return True


def _backup(home, prefix, path):
    backups = home / ".local/state/dotfiles/backups"
    backups.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix=prefix, dir=backups))
    shutil.move(str(path), backup / path.name)
    return backup


def check(repository, home):
    shared = shared_skills_dir(home)
    source = rule_source(repository)
    target = rule_target(home)
    if not _is_same_dir_link(gemini_skills_link(home), shared):
        return False
    if not (source.is_file() and target.is_symlink() and target.exists() and target.samefile(source)):
        return False
    gemini_rules = home / ".gemini/config/rules"
    for config_dir in t3_antigravity_config_dirs(home):
        if not _is_same_dir_link(config_dir / "rules", gemini_rules):
            return False
    return True


def apply(repository, home):
    shared = shared_skills_dir(home)
    skills_link = gemini_skills_link(home)
    source = rule_source(repository)
    target = rule_target(home)
    gemini_rules = home / ".gemini/config/rules"
    t3_configs = t3_antigravity_config_dirs(home)

    if not source.is_file():
        raise RuntimeError(f"缺少规则源文件：{source}")

    # Validate everything before making any filesystem changes.
    if not _is_same_dir_link(skills_link, shared) and os.path.lexists(skills_link):
        if not _is_migrable_skills_dir(skills_link, shared):
            raise RuntimeError(
                f"需要先检查并迁移已有技能目录或链接：{skills_link}；原内容已保留"
            )

    if not (target.is_symlink() and target.exists() and target.samefile(source)):
        if os.path.lexists(target) and not (
            target.is_file()
            and not target.is_symlink()
            and (target.stat().st_size == 0 or target.read_bytes() == source.read_bytes())
        ):
            raise RuntimeError(f"需要先比较并合并已有规则：{target}；原内容已保留")

    for config_dir in t3_configs:
        t3_rules = config_dir / "rules"
        if _is_same_dir_link(t3_rules, gemini_rules):
            continue
        if os.path.lexists(t3_rules):
            if t3_rules.is_symlink() or not t3_rules.is_dir() or any(t3_rules.iterdir()):
                raise RuntimeError(
                    f"需要先检查并合并已有 T3 规则目录：{t3_rules}；原内容已保留"
                )

    # Apply changes.
    shared.mkdir(parents=True, exist_ok=True)
    if not _is_same_dir_link(skills_link, shared):
        if os.path.lexists(skills_link):
            _backup(home, "gemini-skills-", skills_link)
        skills_link.parent.mkdir(parents=True, exist_ok=True)
        skills_link.symlink_to(os.path.relpath(shared, skills_link.parent))

    if not (target.is_symlink() and target.exists() and target.samefile(source)):
        if os.path.lexists(target):
            _backup(home, "gemini-rules-", target)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(os.path.relpath(source, target.parent))

    for config_dir in t3_configs:
        t3_rules = config_dir / "rules"
        if _is_same_dir_link(t3_rules, gemini_rules):
            continue
        if os.path.lexists(t3_rules):
            _backup(home, "t3-gemini-rules-", t3_rules)
        t3_rules.symlink_to(str(gemini_rules))
