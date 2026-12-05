# Herdr 桌面版改用默认布局

1. 已确认
   - 使用新版内置 `main`；跨设备只同步 Blue Light 深浅主题、快捷键和 Klaude 启动入口。
   - 永久跳过旧桌面版步骤，保留已发布的步骤正文、历史登记和旧 TUI 链接清理。
   - 已发布迁移保留各设备的个人布局与运行状态；旧受管资产转为本机副本。
   - 本机退役旧 `klaude` 布局及其四个专用插件，保留内置 `main` 和 Klaude 启动入口。
2. 已验证
   - 本机执行 `scripts/dotfiles.sh update --component herdr` 后，组件状态无待办；Herdr 运行 `main`、无报错；Blue Light 和 Klaude 启动配置已核对。
   - 旧布局、该布局的状态和四个专用插件已移至 `~/.local/state/dotfiles/backups/herdr-default-layout-um9u06hu/retired-klaude-layout/`。
   - 仓库多余的 `config/.config/herdr-app/settings.json` 已移至废纸篓；本机设置文件的 SHA-256 校验值不变。
   - `uv run --no-project python -m unittest discover -s tests -p 'test_herdr_default_layout.py' -v`：三项通过，含 Herdr 链接的 Stow 预演测试。
   - `config` 包已默认忽略 `.DS_Store`；对本机运行不带 `--ignore` 的 Stow 预演通过，无链接变更。仓库和家目录的 `.DS_Store` 校验值均不变。
3. 下一步
   - 其他 Mac 按安装指南更新；用过个人布局的设备切回 `main`。