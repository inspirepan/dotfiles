# 2027-01-01：终端与 Agent 配置整理

1. 已确认：Rex 为主，保留 Ghostty、OpenCode；不安装 lark-cli。
2. 已应用：`updates/20270101-004` 至 `008`，Gemini 技能与 T3 Code 规则已链接。
   - 普通 `~/.zshrc` 加载 `zsh/.config/zsh/dotfiles.zsh`，安装器追加项留本机。
   - Klaude 采用本机模型偏好；Claude Code、Herdr 停止部署。移除 Grok、Hermes、LM Studio、Otty 启动项，未卸载应用。
   - 本机备份在 `~/.local/state/dotfiles/backups/`。应用清单见 `Brewfile`，已有手动安装未替换。
3. 已验：106 项单测通过；`scripts/dotfiles.sh check` 无待办；Klaude 配置有效，Rex terminfo 与 SSH 静态检查通过，agent-browser 用本机 Chrome 验证交互。
4. 下一步：新开 Rex 标签页核对 `echo $TERM`；未实测远端 SSH 或全新 Mac 安装。
