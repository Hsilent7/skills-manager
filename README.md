# Skills Manager | 技能管理中心

Windows x64 · 中文桌面版 · MIT · v1.5.0

[下载 Windows 免安装版](https://github.com/Hsilent7/skills-manager/releases/latest) · [历史版本](https://github.com/Hsilent7/skills-manager/releases)

统一管理本机 AI 技能。搜索 GitHub 公开仓库、导入技能、关联支持本地技能的 AI 平台，或从回收站恢复文件。运行管理中心无需安装 Codex 或 Python。

## 开始使用

1. 在发布页的 Assets 下载 `SkillsManager-Desktop-1.5.0-win-x64.zip`。
2. 右键选择「全部解压」，双击解压目录中的 `SkillsManager.exe`。
3. 首次打开选择独立技能库或已有技能目录。
4. 点击「技能市场」，输入关键词后点击「搜索 GitHub」，浏览仓库并选择技能导入。也可以直接粘贴仓库地址。
5. 在「AI 平台」设置实际技能目录，确认后关联技能。目标应用需要支持本地技能。

关闭桌面窗口会结束本次服务。需要 Microsoft Edge WebView2 Runtime。程序未签名，请从本仓库发布页下载。升级前请退出旧版。

## 主要功能

- 独立技能库、自定义目录、搜索和收藏。
- GitHub 在线搜索、仓库技能目录浏览、PPT Master 等名称变体匹配。
- 平台目录建议、手动配置、关联与取消关联。
- SKILL.md 编辑、保存前备份、备份比较、回收站与恢复。
- 技能组合清单、同名提示。
- 手动检查管理中心更新，查看说明并确认后下载。可校验的 Windows 发布包会在关闭程序后替换并重启。

## 文件和权限

程序使用本机回环地址显示桌面界面。技能库和备份保存在 `%LOCALAPPDATA%\SkillsManager`，自定义目录由用户选择。目录联接中的修改会影响原技能。联网搜索、导入和检查更新会访问 GitHub。匿名访问可能遇到频率限制。安装技能前请检查来源、许可和依赖。备份可能含个人资料，分享前请检查。

自动更新需要程序所在目录可写以及发布附件的 SHA-256 摘要。更新前程序会保留 `.previous` 副本。旧版需手动升级一次。

## 开发

Windows、Python 3.12 环境中执行：

```powershell
python -m pip install -r requirements.txt
python verify.py
python manager.py
python -m PyInstaller --onefile --windowed --name SkillsManager --collect-all webview --add-data "index.html;." manager.py
```

需要 WebView2 Runtime。分发时附带 LICENSE 和第三方许可。
