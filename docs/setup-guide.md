# 新设备初始化与已有设备更新

- 新设备：按本指南安装前置工具；安装好 uv、Node.js（含 npx）、GNU Stow 后，Phase 3 执行 `scripts/dotfiles.sh init`，创建 Stow 链接并验证当前更新；继续其余手动配置。
- 已有设备：先拉取 dotfiles，再执行 `scripts/dotfiles.sh check`（或 `status`），按建议处理冲突后执行 `scripts/dotfiles.sh update`。
- `status` 与 `check` 是同一只读检查：默认只显示待办、冲突和建议，无待办时只输出一行；加 `--verbose` 查看完整结果。`--verbose` 仅支持这两个命令。
- 日常检查只调用未登记步骤的 `check`；已登记且正文哈希未变的步骤显示“已登记（未复查）”，不反复检查字体等偏好。所有已登记步骤仍校验正文哈希，`update/init` 继续按原流程检查和应用配置。
- 全量检查独立检查技能本地来源、入口和旧 SHA ref，并对现有 Stow 包运行 `stow --simulate --verbose=1 --no-folding`；遵守 Stow 默认、全局和包内忽略规则，识别已有目录折叠链接。技能检查不联网确认最新版；Stow 预演列出待建链接或冲突，缺少 GNU Stow 会报错。
- 普通文件或错误链接先比较、合并并备份，目录链接先确认归属；检查命令不会覆盖内容、安装技能或创建本机状态。
- 单独检查或更新：`scripts/dotfiles.sh status --component herdr`、`scripts/dotfiles.sh update --component herdr`；可选 `agents`（共享指令与技能）、`karabiner`、`codexbar`、`herdr`、`tinycast`，可重复指定 `--component`。
- 不指定组件仍全量运行；`init` 不支持组件筛选。各组件共用本机记录 `~/.local/state/dotfiles/updates.json`，不入库。
- 组件检查仅检查所选组件的未登记步骤，选中 `agents` 时也检查技能；组件模式跳过 Stow 只读预演，检查全部链接请运行不带 `--component` 的 `status/check`。
- `status/check` 保留原退出语义：发现待办或冲突仍可返回 0；读取、验证或执行检查失败时非零退出，需同时查看输出。
- 更新按 `updates/` 文件顺序运行；每台机器独立保存验证记录；失败停在当前步骤，解决后原命令重试。
- Claude / Codex 共用 MD 已列为首个步骤；遇到有不同内容的本机 MD 会停止，合并后重试，不覆盖。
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

9. 创建 `~/.zshenv.secret`，写入 API key：

```bash
export YOUTU_API_KEY="..."
```

这是当前 Klaude 主模型所需的密钥，文件不入库。首次 Stow 前 `.zshrc` 尚未加载它，启动前需显式 source。

10. 启动 agent：

```bash
source ~/.zshenv.secret
cd ~/code/dotfiles && klaude --model gpt-6.1-sol@youtu-openai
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
> 这些变量已写在 `zsh/.zshrc` 中，Phase 3 stow 后永久生效。

```bash
brew bundle --file=~/code/dotfiles/Brewfile
```

其中也会安装 `fzf` 和 `neovim`，供 `fb` 做上下键交互选文件并直接进入只读查看；还会安装
`poppler`（PDF 查看 / 渲染）、`summarize` 和 `mole`，以及菜单栏用量查看工具 CodexBar（`codexbar`）。已有设备运行 `scripts/dotfiles.sh update` 补装 CodexBar。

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
- `~/.zshrc` -> `dotfiles/zsh/.zshrc`
- `~/.zsh_aliases` -> `dotfiles/zsh/.zsh_aliases`
- `~/.gitconfig` -> `dotfiles/git/.gitconfig`
- `~/.config/ghostty/config` -> `dotfiles/config/.config/ghostty/config`
- `~/.config/ghostty/themes/blue-light` -> `dotfiles/config/.config/ghostty/themes/blue-light`
- `~/.config/ghostty/themes/blue-light-dark` -> `dotfiles/config/.config/ghostty/themes/blue-light-dark`
- `~/.config/herdr/config.toml` -> `dotfiles/config/.config/herdr/config.toml`
- `~/.config/herdr-app/{keys,settings,programs}.json` -> `dotfiles/config/.config/herdr-app/` 中的对应文件
- `~/.config/herdr-app/themes/tokyo-night*.json` -> `dotfiles/config/.config/herdr-app/themes/` 中的对应主题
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
- `~/.claude/statusline.sh` -> `dotfiles/claude/.claude/statusline.sh`
- `~/.claude/CLAUDE.md` -> `dotfiles/claude/.claude/CLAUDE.md`
- `~/.codex/AGENTS.md` -> `dotfiles/codex/.codex/AGENTS.md` -> `dotfiles/claude/.claude/CLAUDE.md`
- `~/.gemini/AGENTS.md` -> `dotfiles/gemini/.gemini/AGENTS.md` -> `dotfiles/claude/.claude/CLAUDE.md`
- `~/.gemini/config/AGENTS.md` -> `dotfiles/gemini/.gemini/config/AGENTS.md` -> `dotfiles/claude/.claude/CLAUDE.md`
- `~/.gemini/config/rules/lark-whiteboard-style.md` -> `dotfiles/gemini/.gemini/config/rules/lark-whiteboard-style.md`
- `~/.klaude/klaude-config.yaml` -> `dotfiles/klaude/.klaude/klaude-config.yaml`

若 Stow 提示现有文件冲突，先比较内容，不要直接使用 `--adopt`。本机的 `.zshrc` 和 Klaude YAML
可能是普通文件；合并需要保留的差异后，可先备份这些文件再重跑 Stow：

```bash
backup_dir="$(mktemp -d "$HOME/.dotfiles-migration-backup.XXXXXXXX")"
for file in .zshrc .klaude/klaude-config.yaml; do
  if [ -e "$HOME/$file" ] && [ ! -L "$HOME/$file" ]; then
    mkdir -p "$backup_dir/$(dirname "$file")"
    mv "$HOME/$file" "$backup_dir/$file"
  fi
done
stow --no-folding -t ~ zsh git config ssh claude codex gemini klaude
```

Claude Code、Codex 与 Gemini（Antigravity）共用 `claude/.claude/CLAUDE.md`；只修改这一份指令。`codex` Stow 包只维护 `AGENTS.md` 链接，`gemini` Stow 包维护 `AGENTS.md` 与 `config/rules/lark-whiteboard-style.md`，不接管认证、模型或其他本机状态。若 `~/.codex/AGENTS.md`、`~/.gemini/AGENTS.md` 或 `~/.gemini/config/AGENTS.md` 已是普通文件，先比较并合并需要保留的内容，再移走原文件，运行对应的 `stow --no-folding -t ~ codex gemini`；不要强制覆盖。

Claude Code 的 `settings.json` 不入库（会被频繁改写）；Phase 4 从无凭证模板合并 statusline、模型和插件偏好。
Klaude YAML 仅保存模型选择与 provider 开关，禁止加入明文凭证。`/model` 修改可能同步到仓库，提交前检查差异。

### Tinycast 窗口快捷键

- `Brewfile` 在 Apple Silicon、macOS 26+ 上安装 Tinycast。已有设备退出 Tinycast 后运行 `scripts/dotfiles.sh update --component tinycast`，再重新打开应用。
- 更新将 `⌃⌘←` 左半屏、`⌃⌘→` 右半屏、`⌃⌘↑` 最大化合并到 `~/.config/tinycast/settings.json`。仓库只保存窗口快捷键模板，应用在本机回写设置。
- 若更新提示同步文件缺少本机键位，先在 **Backup → Settings File** 关闭再开启同步。已有文件先备份，再选 **Replace** 写出本机设置，随后退出 Tinycast 并重跑更新。新设备首次启用同步时选 **Import**。
- 若 Raycast 仍占用相同快捷键，退出 Raycast 并关闭其登录时启动。

### Herdr app 跨设备配置

`config/.config/herdr-app/` 维护快捷键、字体、提示音、Blue Light 自动深浅主题及 `+` 菜单的 Klaude 启动入口。
`themes/blue-light.json` 和 `themes/blue-light-dark.json` 的终端颜色与 Ghostty 同名主题一致；界面颜色参考 Blue Light VS Code 主题，不同步 Ghostty 的透明度和模糊设置。
`mods/klaude-menu` 和 `mods/klaude-tabs` 是内置菜单和标签栏的个人副本：Klaude 在已安装 agents 中排第一，其他顺序保留，`Cmd+1` 也对应 Klaude。内置 mod 不修改；升级时需自行对比上游变化。
`mods/klaude-agents` 是内置 agents 的个人副本，所有 agent 优先显示自身终端的 OSC 0/2 标题，只去除首尾空白，保留标点和状态符号；不读取同 tab 其他 pane 的标题或 tab 名称。无标题时依次回退到当前文件夹名、程序名、`-`。
Agents 沿用官方 flex 滚动容器，不测量或手算列表宽度；状态、排序、子 agent、时间与 hover 图钉交互沿用官方实现。
`mods/klaude-pane` 是内置 pane 的个人副本，所有 `program.agent` 优先显示自身终端标题；非 agent shell 保持官方程序名逻辑。两份 mod 保留原名称以兼容个人 layout，升级后需手动对比并合并上游更新。
`Cmd+T` 新建标签页，`Cmd+N` 新建 space；旧的 `Cmd+Ctrl` 兼容快捷键已移除。关闭 space 使用菜单或命令面板。
`Cmd+K` 向当前终端发送 `Ctrl+L`，与 Ghostty 配置一致；具体清屏行为由运行中的程序决定，不保证清空滚动历史。
个人 `klaude` 布局的激活边框宽 1 像素，颜色使用主题的 `selection`；与普通边框等宽，避免切换焦点时改变 pane 尺寸。
旧版 `herdr/config.toml` 保留不变。工作区、终端会话、窗口状态、`shared.json`、缓存及内置 mods/layouts/icons 不同步。003 从本机 002 修改后的 `main` 创建个人 `layouts/klaude.json`，保留本机布局其他内容及 `klaude-tabs` 引用，再从匹配的 002 备份逐字节恢复内置 `main`；生成的个人布局不入库。内置布局每次启动会被替换，不能用于持久化自定义。若 `main` 有额外修改或已有不同的 `klaude.json`，更新停止且不覆盖。

另一台 Mac 先安装 Herdr app、Klaude 和配置所用的 TX-02-Variable / Geist 字体（字号 14、缩放 1.1），启动一次 Herdr app 生成默认布局，再拉取 dotfiles 并执行：

```bash
cd ~/code/dotfiles
scripts/dotfiles.sh status
scripts/dotfiles.sh update
# App 已运行时切换一次；由原生命令持久化布局选择，不重启 app/core。
herdr-app do layout.switch '{"name":"klaude"}'
```

新设备仍使用 `scripts/dotfiles.sh init`。更新步骤先备份已有同名配置到 `~/.local/state/dotfiles/backups/herdr-app-*/`，再逐文件建立链接，不替换整个配置目录，也不重启 app 或 core。
003 的迁移前文件保存在 `~/.local/state/dotfiles/backups/personal-herdr-layout-*/`，重复执行不再备份；003 登记完成后取代 002，避免后续更新重新修改内置 `main`。003 仅迁移布局文件，不修改 `shared.json`；每台机器在 app 已运行时执行一次上述原生切换命令，保留最新共享状态，不修改 space/tab/pane 运行内容。
004 接管个人 mod 文件链接的检查；链接丢失或被替换时先备份本机文件再恢复，不再修改内置布局。
006 备份个人布局并将其中的 agents 切换为个人副本，逐文件维护 mod 链接；缺少布局或 agents 块不匹配时停止，不修改 `main` 或 `shared.json`。
007 备份个人布局并将 pane header 切换为个人副本，逐文件维护 mod 链接；缺少布局或 header 冲突时停止，不修改 `main` 或 `shared.json`。
004（20261102）备份个人布局并调整激活边框；若个人边框或 Herdr 的布局运行时状态与目标冲突则停止，保留原内容。
今后修改仓库中的个人配置；如果 app 保存设置时将链接替换为普通文件，先比较需要保留的改动，再运行 `update` 恢复链接（本机文件会先备份）。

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

`~/.zshrc` 会在远端缺少 `xterm-ghostty` terminfo 时自动退回 `TERM=xterm-256color`。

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
npm i -g @anthropic-ai/claude-code
npm i -g @mariozechner/claude-trace
npm i -g agent-browser
npm i -g wrangler
npm i -g pptxgenjs

# 首次安装 agent-browser 后执行一次，下载 Chrome for Testing
agent-browser install
```

### Klaude 与 Claude Code

Agent 配置仅维护这两个工具，不安装或迁移其他 agent 的配置。
Klaude 已在 Phase 0 安装，模型偏好由 Phase 3 的 Stow 管理。当前主模型需要 `YOUTU_API_KEY`，
回退模型需要 `OPENCODE_API_KEY`，放在 `~/.zshenv.secret` 中并加载；运行 `klaude agents` 确认可用。
`klaude auth login` 可交互配置受支持的认证，但不要把模型 provider 名直接当成登录参数；认证文件不入库。
配置中的 `opencode-go` 是 Klaude 的 provider 名称，不需要安装 OpenCode。

Claude 模板为 `templates/claude-settings.json`，记录当前 Bedrock 后端、模型映射、主题、推理强度、插件和状态栏。
这些模型 ID 必须在新机账号中可用；使用其他后端时调整非敏感设置，不要向模板写入凭证。
模板不包含自动授权、跳过权限提示、机器路径或生成 hooks。

先安装官方插件：

```bash
for plugin in pyright-lsp code-review frontend-design code-simplifier skill-creator; do
  claude plugin install "$plugin@claude-plugins-official"
done
```

合并模板，保留原有认证配置、hooks 和无关设置；备份保存在 `~/.claude/settings-backup.*`，含本机配置，不入库：

```bash
(
  set -e
  mkdir -p "$HOME/.claude"
  backup_dir="$(mktemp -d "$HOME/.claude/settings-backup.XXXXXXXX")"
  settings="$HOME/.claude/settings.json"
  if [ -f "$settings" ]; then
    cp -p "$settings" "$backup_dir/original.json"
  else
    printf '{}\n' > "$backup_dir/original.json"
  fi
  jq -s '.[0] * .[1]' "$backup_dir/original.json" \
    ~/code/dotfiles/templates/claude-settings.json > "$backup_dir/merged.json"
  cp "$backup_dir/merged.json" "$settings"
)
```

凭证准备好后运行 `claude`，确认 Bedrock 登录、状态栏和插件正常。
如果使用 Herdr，执行 `herdr integration install claude`，再用 `herdr integration status` 检查。
这会生成并维护 SessionStart hook，不复制旧机器的 hook 文件或绝对路径。
Klaude 在 Herdr 中无需复制 Claude hook；按实际支持情况检查侧栏状态。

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

`inspirepan/agent-skills` 只维护自写和持续改写的技能（含 `commit`）；第三方正文保留在各自上游。`Skillfile.json` 的顶层记录 9 项自有技能，`sources` 记录 36 项第三方技能；只维护来源、启用列表与 `replaces`，不锁提交。全部 45 项统一通过最新版 Vercel Skills CLI 跟上游更新，下载、共享目录、Agent 链接与安装记录均由 CLI 管理。commit 正文迁出后，dotfiles 不再存技能正文。第三方通用能力优先使用 Anthropic 官方源。

```bash
~/code/dotfiles/scripts/setup-skills.sh --check
~/code/dotfiles/scripts/setup-skills.sh
# Refresh enabled skills after adding entries or migrating sources.
~/code/dotfiles/scripts/setup-skills.sh --update
# Routine updates for installed skills.
npx skills update -g -y
```

- Codex / klaude 读取 `~/.agents/skills/`；Gemini / Antigravity 通过 `20261203-002-gemini-shared-skills-and-rules` 将 `~/.gemini/config/skills` 整体链接到 `~/.agents/skills/`（同时将 `~/.gemini/config/rules` 链接进已存在的 T3 Code Antigravity 隔离目录）；Claude Code 使用 CLI 建立的链接。
- GitHub 安装调用 `npx --yes skills@latest add <owner/repo> --global --agent codex claude-code --skill <启用项> --yes --json`；飞书官方 well-known 来源使用同样的显式技能选择，省略不支持的 `--json`。
- 同步前检查已有目录与原生 `.skill-lock.json`；同名个人目录、独立 Claude 内容、断链保留，退出码 2，阻止增量步骤登记完成。
- 唯一旧链接例外是 `commit`：共享入口必须是精确解析到当前仓库 `skills/commit` 的 symlink，Claude 入口缺失或 symlink 解析到同一目标，且无外来锁归属。即使正文已随拉取删除也可迁移；安装前用 `shutil.move` 备份链接到 `~/.local/state/dotfiles/backups/` 唯一目录并打印路径，不删除个人内容。备份链接不包含正文；正文由上游维护。
- 默认补齐缺项、迁移来源并解除旧 SHA ref；`--update` 即使已安装也刷新全部无冲突启用项。明确切换来源时用 `replaces` 声明原仓库，未登记或独立个人内容仍保留并报冲突。
- `--check` 只读检查本地来源、布局与旧 SHA ref；不联网检查上游是否有更新，也不迁移旧链接。`dotfiles update` 只应用设备步骤，已完成步骤不因上游发布而强制重跑；005 承载解除锁定，006 承载 commit 启用，001..005 不改写。
- 不直接编辑已安装副本；自有技能修改上游源码，日常统一运行 `npx skills update -g -y`，不再修改 SHA。
- 安装器不会因启用列表缩小而卸载技能；定向设备清理步骤或手动 `npx skills remove` 明确选择技能与 Agent。
- 2026-11-07 精简：设备步骤 `20261107-001-prune-global-skills` 仅移除全局 `playwright`（`openai/skills`）、`unslop`、`ketchup-video`、`no-comments`、`make-bot-ui`（后四项来自 `backnotprop/pstack`）。步骤固定已核对路径的 `skills@1.7.4`，仅卸载锁归属匹配的安装；其他来源或无锁记录的个人安装保留，独立个人入口报冲突。运行 `scripts/dotfiles.sh status --component agents`、`scripts/dotfiles.sh update --component agents` 检查并应用。
- pstack 的安装范围由 `Skillfile.json` 明确列出，只含七条通用原则。已有设备运行 `scripts/dotfiles.sh update --component agents`。`20261118-001-prune-pstack-skills` 将已停用的同源技能及链接移入废纸篓，再用 `npx skills remove` 清理安装记录。
- `submit-pr` 仅由 `klaude-code` 项目单独卸载。
- 飞书官方来源 `https://open.feishu.cn/lark-cli/skills/regular` 只启用 `lark-doc`、`lark-wiki`、`lark-whiteboard`、`lark-drive`、`lark-shared`，禁止整套安装。新机 `scripts/dotfiles.sh init` 按此范围安装；已有设备运行 `scripts/dotfiles.sh status --component agents` 和 `scripts/dotfiles.sh update --component agents`，由 `20261107-002-lark-document-skills` 补齐缺项并清理同源未启用的受管 `lark-*`。无锁和其他来源目录保留，独立客户端内容阻止删除。
- klaude 不再打包或自动安装技能；旧隐藏目录保留但不再发现。
- 会话日志技能名为 `klaude-session-logs`；增量步骤通过原生 CLI 移除受管的旧 `session-logs`，个人同名内容保留。
- 历史 003 仅为旧技能移除保留 `skills@1.7.4` 与当时的 Agent 列表；不参与新版技能安装，已发布步骤不改写。


## Phase 7：密钥（补充）

在 `~/.zshenv.secret` 中补充其余 API key（`YOUTU_API_KEY` 已在 Phase 0 设置）：

```bash
export OPENCODE_API_KEY="..."
# ... 其他密钥
```

当前 Claude 模板使用 AWS Bedrock，需要自行配置 AWS 凭证与模型访问权限；不能只设置 `ANTHROPIC_API_KEY`。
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
