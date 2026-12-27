## Windows x64 免安装版

下载 **SkillsManager-Desktop-1.6.0-win-x64.zip**，全部解压后双击 `SkillsManager.exe`。需要 Microsoft Edge WebView2 Runtime，无需安装 Python 或 Codex。程序未签名。

## 新功能和改进

- 换用叠层星芒图标，侧栏按「技能库」和「管理」分组。个人技能可在卡片上直接启用或禁用。
- 搜索框右侧可切换卡片和紧凑列表，程序会记住上次的选择。
- 技能市场支持按 Enter 搜索 GitHub。更换关键词后会忽略过期搜索结果，并准确区分名称前缀相同的仓库。

## 修复

- 修复备份中心「比较说明」因编码错误而无法显示差异的问题。
- 修复技能更新跳过确认的问题。取消后保留详情窗口，不提交更新任务。

## 从旧版升级

v1.5.0 用户可以点击「检查管理中心更新」。手动升级请先退出旧版，再解压到新文件夹。技能库、平台配置和备份仍保存在 `%LOCALAPPDATA%\SkillsManager`，外部技能目录保持原位。

如需核对下载文件，请用 PowerShell 运行 `Get-FileHash .\SkillsManager-Desktop-1.6.0-win-x64.zip -Algorithm SHA256`，与附件 `SHA256SUMS.txt` 比较。
