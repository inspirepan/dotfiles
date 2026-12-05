# Herdr 桌面版改用默认布局

1. 已确认
   - 使用新版内置 `main`；跨设备只同步 Blue Light 深浅主题、快捷键和 Klaude 启动入口。
   - 永久跳过旧桌面版步骤，保留已发布的步骤正文、历史登记和旧 TUI 链接清理。
   - 已有个人布局与运行状态留在本机；旧受管资产转为本机副本。
2. 已验证
   - `uv run --no-project python -m unittest discover -s tests -v`：83 项通过，覆盖首次更新、旧设备、链接归属和重复更新。
   - 本机已运行 `scripts/dotfiles.sh update --component herdr`；组件无待办，Stow `config` 预演无变更。
   - `main.json` 内容未变，Herdr 状态为 `main`、无报错；主题选择、键位链接和 Klaude 启动定义已核对。
3. 下一步
   - 当前未提交。变更发布后，其他 Mac 按安装指南更新；用过个人布局的设备切回 `main`。