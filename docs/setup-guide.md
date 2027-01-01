# 新设备初始化与已有设备更新

- 新设备：按本指南安装前置工具；安装好 uv、Node.js（含 npx）、GNU Stow 后，Phase 3 执行 `scripts/dotfiles.sh init`，创建 Stow 链接并验证当前更新；继续其余手动配置。
- 已有设备：先拉取 dotfiles，再执行 `scripts/dotfiles.sh check`（或 `status`），按建议处理冲突后执行 `scripts/dotfiles.sh update`。
- `status` 与 `check` 是同一只读检查：默认只显示待办、冲突和建议，无待办时只输出一行；加 `--verbose` 查看完整结果。`--verbose` 仅支持这两个命令。
- 日常检查只调用未登记步骤的 `check`；已登记且正文哈希未变的步骤显示“已登记（未复查）”，不反复检查字体等偏好。所有已登记步骤仍校验正文哈希，`update/init` 继续按原流程检查和应用配置。
- 全量检查独立检查技能本地来源、入口和旧 SHA ref，并对现有 Stow 包运行 `stow --simulate --verbose=1 --no-folding`；遵守 Stow 默认、全局和包内忽略规则，识别已有目录折叠链接。技能检查不联网确认最新版；Stow 预演列出待建链接或冲突，缺少 GNU Stow 会报错。
- 普通文件或错误链接先比较、合并并备份，目录链接先确认归属；检查命令不会覆盖内容、安装技能或创建本机状态。
- 单独检查或更新：`scripts/dotfiles.sh status --component rex`、`scripts/dotfiles.sh update --component rex`；可选 `agents`（共享指令与技能）、`karabiner`、`codexbar`、`herdr`（仅迁移）、`tinycast`、`rex`、`zsh`，可重复指定 `--component`。
- 不指定组件仍全量运行；`init` 不支持组件筛选。各组件共用本机记录 `~/.local/state/dotfiles/updates.json`，不入库。
- 组件检查仅检查所选组件的未登记步骤，选中 `agents` 时也检查技能；组件模式跳过 Stow 只读预演，检查全部链接请运行不带 `--component` 的 `status/check`。
- `status/check` 保留原退出语义：发现待办或冲突仍可返回 0；读取、验证或执行检查失败时非零退出，需同时查看输出。
- 更新按 `updates/` 文件顺序运行；每台机器独立保存验证记录；失败停在当前步骤，解决后原命令重试。
- Codex、Klaude 和 Gemini 共用 `codex/.codex/AGENTS.md`。遇到个人指令差异先合并。
- 新增配置变化时同时新增更新步骤，格式见 `updates/README.md`。

# 新 Mac 设置指南

用于初始化一台全新 macOS 机器的有序清单。

Phase 0 需要手动完成（bootstrap agent）。从 Phase 1 开始，在 dotfiles 目录启动
`klaude`，让 agent 按本指南执行剩余步骤。标记为 `[manual]` 的项目需要人工介入。

## Phase 0：手动 Bootstrap

在新机器上打开终端，按顺序执行：

1. 登录 Apple 账户
2. 安装 WeChat 并登录
3. 安装微信输入法（从微信官网获取）
4. 安装 [FlClash](https://github.com/chen08209/FlClash/releases/)，导入订阅并配置代理
5. 安装 Chrome，登录并同步扩展 / 书签
6. 安装 Homebrew：

先运行 `xcode-select -p` 检查 Command Line Tools；尚未安装时执行 `xcode-select --install` 并完成系统对话框，再安装 Homebrew。

```bash
export https_proxy=http://localhost:7890
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
echo 'eval "$(/opt/homebrew/bin/brew shellenv zsh)"' >> ~/.zprofile
eval "$(/opt/homebrew/bin/brew shellenv zsh)"
brew completions link
```

7. 登录 GitHub 并克隆 dotfiles：

```bash
brew install gh
gh auth login          # 选 SSH，会自动生成 key 并上传

# 克隆前先关掉 FlClash 的 TUN（虚拟网卡）模式，否则 SSH 连接会被截断
mkdir -p ~/code
git clone git@github.com:inspirepan/dotfiles.git ~/code/dotfiles
# 克隆完成后可以重新开启 TUN
```

8. 安装 uv 和 klaude：

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv tool install klaude-code
```

9. 运行 `klaude auth login`，按提示登录 ChatGPT。认证文件仅保存在本机。

10. 启动 agent：

```bash
cd ~/code/dotfiles && klaude
```

> 从此处开始，告诉 klaude "按 docs/setup-guide.md 从 Phase 1 开始执行"。

---

## Phase 1：Homebrew 全量安装

> 如果代理已开启可跳过镜像配置。否则在执行 `brew bundle` 前临时设置国内镜像，避免从官方 `formulae.brew.sh` 下载大 JSON / bottle 卡顿：
>
> ```bash
> export HOMEBREW_API_DOMAIN="https://mirrors.tuna.tsinghua.edu.cn/homebrew-bottles/api"
> export HOMEBREW_BOTTLE_DOMAIN="https://mirrors.tuna.tsinghua.edu.cn/homebrew-bottles"
> export HOMEBREW_AUTO_UPDATE_SECS=86400
> ```
>
> 这些变量已写在 `zsh/.config/zsh/dotfiles.zsh` 中，Phase 3 stow 后永久生效。

```bash
brew bundle --file=~/code/dotfiles/Brewfile
```

Brewfile 包含 OpenCode、`codex`、`antigravity-cli`（`agy`）、Antigravity、`t3-code@nightly` 和 `rex-app`（Superlogical Rex）。已有设备只补缺项，保留已有手动安装，不要直接覆盖同名应用。

其中也会安装 `fzf` 和 `neovim`，供 `fb` 做上下键交互选文件并直接进入只读查看；还会安装
`poppler`（PDF 查看 / 渲染）和 `mole`，以及菜单栏用量查看工具 CodexBar（`codexbar`）。已有设备运行 `scripts/dotfiles.sh update` 补装 CodexBar。

以下包需要 sudo 安装 pkg，agent 无法自动执行，需手动在终端运行：

```bash
brew install --cask karabiner-elements  # 键盘映射
brew install --cask tailscale-app       # VPN（必须用 cask，formula 只有 CLI 没有菜单栏 GUI）
brew install --cask font-sf-mono        # Apple 字体
brew install --cask font-sf-pro         # Apple 字体
```

## Phase 2：Oh-my-zsh + 插件

运行初始化脚本：

```bash
~/code/dotfiles/scripts/setup-omz.sh
```

这会安装：
- oh-my-zsh
- zsh-autosuggestions
- zsh-syntax-highlighting
- jj.zsh-theme（带 jj/git 支持的自定义提示符）

核对账户的登录 shell：`dscl . -read "/Users/$USER" UserShell`，正常应为 `/bin/zsh`。
只有当前不是 zsh 时才需要手动切换，不必改成 Homebrew zsh。

## Phase 3：Stow 配置文件

```bash
cd ~/code/dotfiles
scripts/dotfiles.sh init
```

这会创建以下符号链接：
- `~/.config/zsh/dotfiles.zsh` -> `dotfiles/zsh/.config/zsh/dotfiles.zsh`
- `~/.config/rex/init.lua` -> `dotfiles/config/.config/rex/init.lua`
- `~/.zsh_aliases` -> `dotfiles/zsh/.zsh_aliases`（`gclone` 是 `gc1` 的别名）
- `~/.gitconfig` -> `dotfiles/git/.gitconfig`
- `~/.config/ghostty/config` -> `dotfiles/config/.config/ghostty/config`
- `~/.config/ghostty/themes/blue-light` -> `dotfiles/config/.config/ghostty/themes/blue-light`
- `~/.config/ghostty/themes/blue-light-dark` -> `dotfiles/config/.config/ghostty/themes/blue-light-dark`
- `~/.warp/themes/blue-light.yaml` -> `dotfiles/config/.warp/themes/blue-light.yaml`
- `~/.warp/themes/blue-light-dark.yaml` -> `dotfiles/config/.warp/themes/blue-light-dark.yaml`
- `~/.config/ripgrep/config` -> `dotfiles/config/.config/ripgrep/config`
- `~/.config/nvim/init.lua` -> `dotfiles/config/.config/nvim/init.lua`
- `~/.config/jj/config.toml` -> `dotfiles/config/.config/jj/config.toml`
- `~/.config/jjui/config.toml` -> `dotfiles/config/.config/jjui/config.toml`
- `~/.config/zed/settings.json` -> `dotfiles/config/.config/zed/settings.json`
- `~/.config/karabiner/karabiner.json` -> `dotfiles/config/.config/karabiner/karabiner.json`
- `~/.config/git/ignore` -> `dotfiles/config/.config/git/ignore`
- `~/.ssh/config` -> `dotfiles/ssh/.ssh/config`
- `~/.codex/AGENTS.md` -> `dotfiles/codex/.codex/AGENTS.md`
- `~/.gemini/AGENTS.md` -> `dotfiles/gemini/.gemini/AGENTS.md` -> `dotfiles/codex/.codex/AGENTS.md`
- `~/.gemini/config/AGENTS.md` -> `dotfiles/gemini/.gemini/config/AGENTS.md` -> `dotfiles/codex/.codex/AGENTS.md`
- `~/.gemini/config/rules/lark-whiteboard-style.md` -> `dotfiles/gemini/.gemini/config/rules/lark-whiteboard-style.md`
- `~/.klaude/klaude-config.yaml` -> `dotfiles/klaude/.klaude/klaude-config.yaml`

`config` 包通过 `config/.stow-local-ignore` 忽略 `.DS_Store`。

`~/.zshrc` 是本机普通文件，首行 `source "$HOME/.config/zsh/dotfiles.zsh"`。安装器追加内容只留本机。已有设备运行 `scripts/dotfiles.sh update --component zsh`；若提示个人文件冲突，先备份，再保留加载行和本机专用段落，避免重复加载旧核心。

`zsh` 更新会先备份再移除 Otty 安装器或旧迁移步骤写入的已知启动块。自定义内容保留。

其他 Stow 冲突先比较、合并并备份，不要直接使用 `--adopt`。处理完执行 `stow --no-folding -t ~ zsh git config ssh codex gemini klaude`。

`Klaude`、Codex 与 Gemini（Antigravity）共用 `codex/.codex/AGENTS.md`；只修改这一份指令。已有设备运行 `scripts/dotfiles.sh update --component agents`，将指向仓库旧路径的 `~/.claude/CLAUDE.md` 链接移到备份目录，保留个人文件。`gemini` Stow 包维护 `AGENTS.md` 与 `config/rules/lark-whiteboard-style.md`，不接管认证、模型或其他本机状态。若 `~/.codex/AGENTS.md`、`~/.gemini/AGENTS.md` 或 `~/.gemini/config/AGENTS.md` 已是普通文件，先比较并合并需要保留的内容，再移走原文件，运行对应的 `stow --no-folding -t ~ codex gemini`；不要强制覆盖。

Klaude YAML 仅保存模型选择与 provider 开关，禁止加入明文凭证。`/model` 修改可能同步到仓库，提交前检查差异。

### Rex 与 Ghostty 并存

1. 启动 Rex，运行 `rex version` 和 `rex skill status`。需要集成时执行 `rex skill setup --agent codex`。保留 Ghostty。
2. 快捷键：`scripts/dotfiles.sh update --component rex` 将 `~/.config/rex/init.lua` 链接到 `config/.config/rex/init.lua`。同内容文件先备份；个人差异先合并，移走原文件后重试。修改后运行 `rex config check` 和 `rex config reload`。
3. 桌面偏好：`uv run scripts/rex-preferences.py check` 比较字体、主题、标签和布局等设置。
   - 从本机更新仓库：`uv run scripts/rex-preferences.py export`，检查 `templates/rex-preferences.json` 的差异。
   - 从仓库恢复：先退出 Rex，在 Ghostty 运行 `uv run scripts/rex-preferences.py restore`，再打开 Rex。只覆盖快照中的偏好，保留其他 ID 的自定义主题。
   - 备份目录：`~/.local/state/dotfiles/backups/rex-*/`。不迁移主机、会话、认证和 SSH 设置。

4. 确认 CLI 在 PATH 后再运行 `scripts/dotfiles.sh update --component rex`，用 `rex terminfo status` 核实 `xterm-rex`。本机 OpenSSH 7.8+ 对所有 SSH 目标将 `xterm-rex` 降级为 `xterm-256color`，不改 `~/.ssh/config.local`。

### Tinycast 窗口快捷键

- `Brewfile` 在 Apple Silicon、macOS 26+ 上安装 Tinycast。已有设备退出 Tinycast 后运行 `scripts/dotfiles.sh update --component tinycast`，再重新打开应用。
- 更新将 `⌃⌘←` 左半屏、`⌃⌘→` 右半屏、`⌃⌘↑` 最大化合并到 `~/.config/tinycast/settings.json`。仓库只保存窗口快捷键模板，应用在本机回写设置。
- 若更新提示同步文件缺少本机键位，先在 **Backup → Settings File** 关闭再开启同步。已有文件先备份，再选 **Replace** 写出本机设置，随后退出 Tinycast 并重跑更新。新设备首次启用同步时选 **Import**。
- 若 Raycast 仍占用相同快捷键，退出 Raycast 并关闭其登录时启动。

### 已有设备停用 Herdr 与 Claude Code

- `scripts/dotfiles.sh update --component herdr --component agents`：受管 Herdr 配置和状态栏脚本转为本机副本，备份受管 Claude 技能链接；不卸载应用或清除个人设置。
- 旧集成用 `herdr integration status` 核对后，按客户端运行 `herdr integration uninstall <target>`。仅移除 Rex 的 Claude 集成用 `rex skill remove --agent claude`。

### 可选：公司自部署 GitLab

- `~/.ssh/config` 会读取本机 `~/.ssh/config.local`。将公司 SSH 入口和专用 `IdentityFile` 放在此文件中，权限设为 `600`；本机文件不由 Stow 管理，也不入库。
- 在本机生成专用 SSH 密钥，只上传公钥到 GitLab 的 SSH Keys；私钥不入库。先确认 GitLab 网页地址及仓库的 SSH Clone 地址，两者可能使用不同域名。
- `glab` 由 Brewfile 安装。PAT 需要管理 MR 时使用 `api` scope，权限仍受项目角色和保护分支限制；优先设置短有效期。
- 使用 `glab auth login --hostname <web-host> --ssh-hostname <ssh-host> --api-protocol https --git-protocol ssh --stdin < <token-file>` 登录。令牌文件权限设为 `600`；当前 glab 默认优先将凭证存入 macOS Keychain，不把 PAT 放进命令参数或 dotfiles。
- 通过 `ssh -T git@<ssh-host>` 和 `glab mr list --repo https://<web-host>/<group>/<project>` 验证登录与读取权限，不用创建 MR 或推送代码来测试。

安装 Ghostty terminfo（让其他设备 SSH 进来时终端渲染正常）：

```bash
~/code/dotfiles/scripts/setup-ghostty-config.sh
~/code/dotfiles/scripts/setup-ghostty-terminfo.sh
```

Ghostty 配置脚本同时处理 macOS 入口的 `config` 和新版 `config.ghostty`；若已有 XDG `config.ghostty`，
也会先备份再链接到仓库配置，避免另一份配置覆盖字体和主题。

Zsh 共享核心会在远端缺少 `xterm-ghostty` terminfo 时自动退回 `TERM=xterm-256color`。

Karabiner：Caps Lock → 左 Command、左 Command → 左 Control、左 Control → Caps Lock。宁芝 82EC-S（VID 1155、PID 20783）在键盘内置此映射，由 Karabiner 接管；平时不再重复映射，Steam 或星露谷物语（含 SMAPI）位于前台时反向还原三个键。其他键盘在这些应用中停用上述映射。

**注意**：Karabiner-Elements 第一次启动时可能不接受符号链接配置。
如果它覆盖了符号链接，就先改为直接复制文件，之后再重新 `stow`。

## Phase 4：开发工具

```bash
# Python
uv python install 3.14 --default

# bun（JavaScript）
curl -fsSL https://bun.com/install | bash

# jj-hunk for splitting mixed files in the commit skill
cargo install jj-hunk
jj-hunk --help

# try（一次性小项目工具）
mkdir -p ~/.local/lib
curl -sL https://raw.githubusercontent.com/tobi/try/refs/heads/main/try.rb > ~/.local/try.rb
curl -sL https://raw.githubusercontent.com/tobi/try/refs/heads/main/lib/tui.rb > ~/.local/lib/tui.rb
curl -sL https://raw.githubusercontent.com/tobi/try/refs/heads/main/lib/fuzzy.rb > ~/.local/lib/fuzzy.rb
chmod +x ~/.local/try.rb
```

### uv 全局工具

```bash
uv tool install ruff
uv tool install pyright
uv tool install ty
uv tool install llm
```

### npm 全局包

```bash
npm i -g pnpm
npm i -g agent-browser
npm i -g wrangler
npm i -g pptxgenjs

agent-browser doctor --offline --quick
# Only if no compatible browser is available:
# agent-browser install
```

### Klaude 与 Agent 工具

- `klaude config validate` 检查模型配置，使用 `klaude auth login` 登录。OpenCode 回退模型需要 `OPENCODE_API_KEY`。
- 用 `command -v agy codex opencode rex agent-browser` 核对 CLI。启动 T3 Code 并设置 Antigravity 后重跑 `scripts/dotfiles.sh update --component agents` 以同步已有隔离目录的规则。

可选恢复 GitHub CLI 别名：`gh alias set co 'pr checkout'`；认证仍由 `gh auth login` 管理。

## Phase 5：主题

字体由 Brewfile 安装，包括 Paper Mono 和 STIX Two Math。TX-02 / TX-02-Variable 需按个人授权手动安装，
来源和备用字体见 [fonts.md](fonts.md)。运行 `ghostty +list-fonts` 核对配置引用的 family name。

Ghostty 主题已通过 stow 管理（`config/.config/ghostty/themes/`），Phase 3 的 stow 会自动创建符号链接。

Warp 主题同样通过 stow 管理（`config/.warp/themes/`），Phase 3 的 stow 会链接到 `~/.warp/themes/`。在 Warp 中打开 **Settings -> Appearance -> Themes**（或快捷键 `Cmd+P` 搜索 `Open Theme Picker`）即可选用 `Blue Light` / `Blue Light Dark`。

VSCode 主题从 dotfiles 安装：

```bash
code --install-extension ~/code/dotfiles/themes/vscode-blue-light/blue-light-0.6.4.vsix
```

主题源文件维护在 `themes/vscode-blue-light/`，如需重新打包：

```bash
cd ~/code/dotfiles/themes/vscode-blue-light
npm i -g vsce
vsce package
```

## Phase 6：共享 Agent Skills

第三方技能用途与来源见 [第三方技能目录](third-party-skills.md)。旧清单、Jakub better 系列、精简后的 Emil 四项均已纳入初始化和增量更新，直接从上游安装。

`inspirepan/agent-skills` 只维护自写和持续改写的技能（含 `commit`）；第三方正文保留在各自上游。`Skillfile.json` 的顶层记录 10 项自有技能，`sources` 记录 36 项第三方技能；只维护来源、启用列表与 `replaces`，不锁提交。全部 46 项统一通过最新版 Vercel Skills CLI 跟上游更新，下载、共享目录、Agent 链接与安装记录均由 CLI 管理。commit 正文迁出后，dotfiles 不再存技能正文。第三方通用能力优先使用 Anthropic 官方源。

```bash
~/code/dotfiles/scripts/setup-skills.sh --check
~/code/dotfiles/scripts/setup-skills.sh
# Refresh enabled skills after adding entries or migrating sources.
~/code/dotfiles/scripts/setup-skills.sh --update
```

- Codex / klaude 读取 `~/.agents/skills/`；Gemini / Antigravity 通过 `20261203-002-gemini-shared-skills-and-rules` 将 `~/.gemini/config/skills` 整体链接到 `~/.agents/skills/`（同时将 `~/.gemini/config/rules` 链接进已存在的 T3 Code Antigravity 隔离目录）。
- GitHub 安装调用 `npx --yes skills@latest add <owner/repo> --global --agent codex --skill <启用项> --yes --json`；飞书官方 well-known 来源使用同样的显式技能选择，省略不支持的 `--json`。
- 同步前检查已有目录与原生 `.skill-lock.json`；同名个人目录、断链保留，退出码 2，阻止增量步骤登记完成。
- 唯一旧链接例外是 `commit`：共享入口必须是精确解析到当前仓库 `skills/commit` 的 symlink，且无外来锁归属。即使正文已随拉取删除也可迁移；安装前用 `shutil.move` 备份链接到 `~/.local/state/dotfiles/backups/` 唯一目录并打印路径，不删除个人内容。备份链接不包含正文；正文由上游维护。
- 默认补齐缺项、迁移来源并解除旧 SHA ref；`--update` 即使已安装也刷新全部无冲突启用项。明确切换来源时用 `replaces` 声明原仓库，未登记或独立个人内容仍保留并报冲突。
- `--check` 只读检查本地来源、布局与旧 SHA ref；不联网检查上游是否有更新，也不迁移旧链接。`dotfiles update` 只应用设备步骤，已完成步骤不因上游发布而强制重跑；005 承载解除锁定，006 承载 commit 启用，001..005 不改写。
- 不直接编辑已安装副本；自有技能修改上游源码，日常统一运行 `scripts/setup-skills.sh --update`，不再修改 SHA。
- 安装器不会因启用列表缩小而卸载技能；定向设备清理步骤或手动 `npx skills remove` 明确选择技能与 Agent。
- 2026-11-07 精简：设备步骤 `20261107-001-prune-global-skills` 仅移除全局 `playwright`（`openai/skills`）、`unslop`、`ketchup-video`、`no-comments`、`make-bot-ui`（后四项来自 `backnotprop/pstack`）。步骤固定已核对路径的 `skills@1.7.4`，仅卸载锁归属匹配的安装；其他来源或无锁记录的个人安装保留，独立个人入口报冲突。运行 `scripts/dotfiles.sh status --component agents`、`scripts/dotfiles.sh update --component agents` 检查并应用。
- pstack 的安装范围由 `Skillfile.json` 明确列出，只含七条通用原则。已有设备运行 `scripts/dotfiles.sh update --component agents`。`20261118-001-prune-pstack-skills` 将已停用的同源技能及链接移入废纸篓，再用 `npx skills remove` 清理安装记录。
- `submit-pr` 仅由 `klaude-code` 项目单独卸载。
- 飞书官方来源 `https://open.feishu.cn/lark-cli/skills/regular` 只启用 `lark-doc`、`lark-wiki`、`lark-whiteboard`、`lark-drive`、`lark-shared`，禁止整套安装。新机 `scripts/dotfiles.sh init` 按此范围安装；已有设备运行 `scripts/dotfiles.sh status --component agents` 和 `scripts/dotfiles.sh update --component agents`，由 `20261107-002-lark-document-skills` 补齐缺项并清理同源未启用的受管 `lark-*`。无锁和其他来源目录保留，独立客户端内容阻止删除。
- klaude 不再打包或自动安装技能；旧隐藏目录保留但不再发现。
- 会话日志技能名为 `klaude-session-logs`；增量步骤通过原生 CLI 移除受管的旧 `session-logs`，个人同名内容保留。
- 历史 003 仅为旧技能移除保留 `skills@1.7.4` 与当时的 Agent 列表；不参与新版技能安装，已发布步骤不改写。


## Phase 7：密钥（补充）

在 `~/.zshenv.secret` 中补充其余 API key（只设置需要的项目）：

```bash
export OPENCODE_API_KEY="..."
export YOUTU_API_KEY="..."  # Optional: image-gen
# ... 其他密钥
```

Klaude 的 provider 认证使用对应环境变量或支持该类型的 `klaude auth login`。不要复制认证 JSON 到 Stow 包，
也不要把 AWS 凭证、API key 或登录状态写入模板。

## Phase 8：应用登录与同步

- [ ] [manual] Notion：登录并同步 workspace
- [ ] [manual] Spotify：登录
- [ ] [manual] Tailscale：登录并授权网络扩展
- [ ] [manual] VSCode：用 GitHub 登录并同步设置 / 扩展
- [ ] [manual] VSCode：核对 Paper Mono、Blue Light 主题、JetBrains 图标主题，以及 Go、Ruff、ty、VisualJJ、Remote SSH 扩展

远端扩展不依赖本机 Settings Sync 自动恢复，连接目标机器后单独核对。


## Phase 9：macOS 偏好设置

运行 defaults 脚本：

```bash
~/code/dotfiles/scripts/macos-defaults.sh
```

这会配置：
- Dock：大小 51，放在右侧，开启放大，隐藏最近使用项目，不按最近使用自动重排 Spaces
- 触发角：左下角调度中心，右下角不分配动作
- 访达：显示路径栏和状态栏，默认搜索当前文件夹，关闭修改扩展名警告，新窗口打开个人目录，列表视图，显示隐藏文件和扩展名，文件夹置顶
- 键盘：F 键用作标准功能键、关闭自动大写、双空格句号、智能破折号 / 引号、拼写纠正
- 台前调度：关闭

剩余需要手动完成：
- [ ] 充电上限设为 80%：**系统设置 -> 电池 -> 充电 -> (i)** -> 设置限制为 80%（需 macOS Tahoe 26.4+；旧版可用 `brew install batt` 后 `sudo batt limit 80`）
- [ ] Karabiner-Elements：启动，授权辅助功能和输入监控权限，确认按键映射已正确加载
- [ ] Stats：启动，授权辅助功能权限，配置菜单栏显示项
- [ ] BetterDisplay：启动，授权辅助功能和屏幕录制权限，配置显示参数
- [ ] Mos：启动，授权辅助功能权限，配置鼠标滚轮平滑和方向
- [ ] Itsycal：启动，授权日历访问权限，配置日期格式
- [ ] Tinycast：启动，在 **Backup → Settings File** 打开同步并选 **Import**，授权辅助功能并开启登录时启动
- [ ] [LongShot](https://longshot.chitaner.com/)：从 Mac App Store 安装，启动并授权屏幕录制权限

## Phase 10：Tailscale 与 SSH

Tailscale 在 Phase 1 通过 cask 安装，Phase 8 登录授权。本阶段配置设备名和远程登录。

1. 设置设备主机名（每台机器上各自执行）：

```bash
tailscale set --hostname=pan-mbp-16   # 按实际机器命名
```

2. [manual] 开启远程登录（macOS sshd），允许其他设备通过 SSH 连入：

   **系统设置 -> 通用 -> 共享 -> 远程登录** -> 打开

3. （可选）如果需要 SSH 到未跑过 dotfiles setup 的机器（如 Linux 服务器），传输 terminfo：

```bash
~/code/dotfiles/scripts/setup-ghostty-terminfo.sh user@remote-host
```

> 跑过 dotfiles setup 的机器已在 Phase 3 安装了 terminfo，不需要再传。

4. 验证：从另一台 Tailscale 设备 SSH 连入：

```bash
ssh panjx@pan-mbp-16
```

> MagicDNS 默认开启，可以直接用主机名。如果和 FlClash TUN 模式冲突，参考 [proxy-tunnel.md](proxy-tunnel.md) 关闭。

## Phase 11：可选 / 按需安装

- [ ] Cloudflare Wrangler：`npm i -g wrangler`
- [ ] OrbStack：`brew install --cask orbstack`，首次启动后完成初始化
  - 核对 `~/.zprofile` 是否按需加载 `~/.orbstack/shell/init.zsh`；保留 Phase 0 的 Homebrew 初始化
  - 运行 `docker context ls`，确认 OrbStack context 及 socket 正常；不复制旧机器的 context 或运行目录
  - 若需要代理，设置 `http://127.0.0.1:7890`，排除 `localhost`；与 FlClash 端口一致
- [ ] FlClash TUN 模式覆写规则（SSH / Cloudflare Tunnel / Tailscale 直连）：
  ```bash
  ~/code/dotfiles/scripts/setup-flclash.sh
  ```
  详细说明见 [proxy-tunnel.md](proxy-tunnel.md)
