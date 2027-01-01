# Dotfiles

个人 macOS dotfiles 仓库。配置文件用 GNU Stow 管理 symlink，手动步骤用 markdown 文档记录，供 agent 阅读后协助配置新机器。

## 目录结构

- `zsh/`, `git/`, `ssh/`, `config/`, `claude/`, `codex/`, `gemini/`, `klaude/` -- stow 包，目录结构镜像 `$HOME`。执行 `cd ~/code/dotfiles && stow --no-folding -t ~ zsh git config ssh claude codex gemini klaude` 创建 symlink。Ghostty 自定义主题在 `config/.config/ghostty/themes/` 中。
- `omz-custom/` -- oh-my-zsh 自定义主题 (`jj.zsh-theme`)，由 `scripts/setup-omz.sh` 链接到 `~/.oh-my-zsh/custom/themes/`。
- `themes/` -- 自定义主题。`themes/vscode-blue-light/` 存放 VSCode 主题源文件和 vsix。
- `Brewfile` -- 所有 Homebrew formulae、cask 和字体。
- 技能正文不在 dotfiles 维护；原 `skills/commit` 迁入 `inspirepan/agent-skills`，第三方技能直接从上游安装。除已知旧 commit 链接外，已有个人安装不自动接管或覆盖。
- `Skillfile.json` -- 自有与第三方来源、启用列表和来源迁移声明，不锁提交；由 `scripts/setup-skills.sh` 调用最新版 Vercel Skills CLI 安装给 Codex / Claude Code，klaude 读取共享目录。
- `templates/` -- 需要合并到本机文件的配置片段，不直接 stow；包含 Claude Code 的无凭证设置和 Tinycast 窗口快捷键。
- `scripts/` -- 辅助脚本（oh-my-zsh 安装、macOS 系统设置、skills 安装）。
- `docs/` -- 安装指南和参考笔记。

## 关键文件

| 文件 | 用途 |
|------|------|
| `docs/setup-guide.md` | 新机器配置清单（Phase 0 手动 bootstrap，Phase 1-10 agent 执行） |
| `docs/fonts.md` | 字体清单（brew 安装） |
| `docs/proxy-tunnel.md` | FlClash TUN 与 Cloudflare Tunnel/Tailscale 共存方案 |
| `Brewfile` | `brew bundle --file=Brewfile` 一次装齐所有包 |
| `scripts/setup-omz.sh` | 安装 oh-my-zsh + 插件 + jj 主题 |
| `scripts/macos-defaults.sh` | 通过 `defaults write` 设置 macOS 系统偏好 |
| `scripts/setup-skills.sh` | 默认补齐和解除旧 SHA 锁定；`--update` 刷新全部无冲突技能；`--check` 只读检查 |
| `scripts/dotfiles.sh` | `init` 初始化、`status/check` 只读检查、`update` 顺序增量更新 |
| `updates/` | 已发布更新不可改写，新增步骤承载后续配置变化 |
| `Skillfile.json` | 来源、启用列表与 `replaces` 声明 |
| `docs/third-party-skills.md` | 第三方技能用途与来源；启用项以 Skillfile.json 为准 |

## 约定

- 配置文件放 stow 包里，文档和手动步骤放 `docs/`。
- 密钥、API key、token 不入库。放在 `~/.zshenv.secret`（被 `.zshrc` source）。
- Agent 配置维护 Klaude、Claude Code，以及 Codex / Gemini（Antigravity）的共享指令入口。`codex/.codex/AGENTS.md` 是 Klaude / Codex / Gemini 的唯一共享指令源；`gemini/.gemini/AGENTS.md` 与 `gemini/.gemini/config/AGENTS.md` 均链接到它。`gemini/.gemini/config/rules/` 维护 Antigravity 全局规则（当前含 `lark-whiteboard-style.md`）；`20261203-002-gemini-shared-skills-and-rules` 将 `~/.gemini/config/skills` 链接到 `~/.agents/skills`，并同步规则到已存在的 T3 Code Antigravity 隔离目录。Claude 的 `settings.json` 与生成 hook 不入库，Klaude 仅维护无凭证配置，认证文件不入库。
- 新增配置时同步更新 `docs/setup-guide.md`。
- Herdr 桌面版使用内置 `main`。只共享 Blue Light、快捷键与 Klaude 启动入口；`archive/herdr-app/` 的旧资产用于保留已有设备的本机副本，不参与 Stow。
- Rex 与 Ghostty 并存。`config/.config/rex/init.lua` 管理快捷键；`scripts/rex-preferences.py` 单独导出、检查和恢复桌面偏好，不同步会话与主机。
- VSCode 配置由其自带的 Settings Sync 管理，不在这里维护。

## 共享技能与设备更新

- 自写／改写技能正文在 `inspirepan/agent-skills`（含 commit）；第三方正文只在上游。10 项自有与 36 项第三方（共 46 项）统一由 `npx skills` 安装更新，跟上游最新版；dotfiles 只维护来源和启用项，不存技能正文、不锁提交。
- `scripts/setup-skills.sh --check` 仅检查本地来源、布局和旧 SHA ref，不联网承诺已是最新；已有个人内容保留并返回 2，不得将冲突标为已完成。
- 日常升级运行 `npx skills update -g -y`；新增启用项或迁移来源运行 `scripts/setup-skills.sh --update`。`dotfiles update` 只应用设备步骤，不强制刷新已完成项。
- 新设备按安装指南运行 `scripts/dotfiles.sh init`；已有设备拉取后运行 `status` 和 `update`。
- 恢复维护时先运行 `scripts/dotfiles.sh status`，读取未完成步骤及其依赖；不要重复加载整份历史。
- `status/check` 同义，默认仅显示待办、冲突与建议，无待办一行；`--verbose` 查看完整检查。已登记步骤仅校验正文哈希，显示“已登记（未复查）”，未登记步骤才调用 `check`；`update/init` 保持原流程。全量检查独立检查技能归属并调用 Stow 只读预演，遵守其忽略规则和目录折叠；组件模式跳过 Stow，选中 `agents` 时检查技能。检查不写状态、不安装，发现待办仍可返回 0；技能检查不联网确认最新版。
- 每次影响设备配置的变化新增 `updates/` 步骤，不改写已发布步骤；见 `updates/README.md`。
- 验证：`uv run --no-project python -m unittest discover -s tests -v`。

- 同名技能只能启用一个来源；明确切换来源时使用 `replaces` 声明原仓库，只有原生锁中归属一致的普通安装目录可迁移；独立个人内容保持冲突。
- 唯一旧链接例外：commit 的共享 symlink 精确解析到当前仓库 `skills/commit`（允许悬空），Claude 入口缺失或 symlink 解析到同一目标，且没有外来锁归属时，安装器先移动链接到 `~/.local/state/dotfiles/backups/` 再安装。006 承载启用，001..005 不改写；`--check` 不备份、不写入。
- 第三方通用能力优先使用 Anthropic 官方源；用户点名的 Emil、Jakub 前端技能保留作者上游。Emil 当前只启用四项，具体列表以清单为准。
- 2026-11-07 精简仅移除全局 `playwright`、`unslop`、`ketchup-video`、`no-comments`、`make-bot-ui`；设备步骤仅卸载锁归属匹配的受管安装，个人内容保留；`submit-pr` 仅在 `klaude-code` 项目卸载，不属于 dotfiles 全局更新范围。
- pstack 通过 `Skillfile.json` 只安装七条通用原则。`20261118-001-prune-pstack-skills` 清理同源的 `poteto-mode`、其余 17 条原则及已停用的七个工具入口。
- 飞书官方来源 `https://open.feishu.cn/lark-cli/skills/regular` 只启用 `lark-doc`、`lark-wiki`、`lark-whiteboard`、`lark-drive`、`lark-shared`；安装始终显式传入启用项，禁止整套安装。`20261107-002-lark-document-skills` 按清单保留集合清理同一 well-known 来源的其他受管 `lark-*`，保留外来来源和无锁个人安装；独立客户端内容阻止删除。其他设备运行 `scripts/dotfiles.sh update --component agents`。
