# Skills Manager | 技能管理中心

Windows x64 · 简体中文 · MIT

在自己的电脑上浏览 Codex 技能，按名称、用途或路径搜索，收藏常用工具。个人技能可切换启用状态、备份、恢复或卸载。系统技能、插件缓存和外部链接只读。扫描结果不等于当前会话加载列表。

## 开始使用

从 GitHub Releases 下载 SkillsManager-1.0.0-win-x64.zip，解压后双击 SkillsManager.exe。无需 Python。程序在默认浏览器打开 http://127.0.0.1:18764 ，只监听本机。使用侧栏「退出服务」结束进程。关闭标签页会保留后台服务。本版本未做代码签名。

## 文件和权限

- 扫描当前用户的 .codex/skills、.agents/skills 和 .codex/plugins/cache。插件仅展示最近修改的缓存版本。
- 启停修改 .codex/config.toml 并保留上一份 config.toml.manager-bak，重启 Codex 生效。
- 备份及来源记录在 %LOCALAPPDATA%/SkillsManager，收藏保存在浏览器。卸载前自动备份。恢复只还原技能目录，不恢复开关和依赖。备份可能包含个人资料，请勿公开分享。
- GitHub 导入和更新需要 Git for Windows。输入公开仓库网址或含 SKILL.md 的 /tree/main/目录 网址。仅支持不含斜杠的分支名。只导入可信技能，附加依赖需另行安装。仅本工具导入的技能记录版本，检查更新比较整个远程分支提交。更新会替换本地文件。
- 旧开发版的 local 备份需自行保留，独立版使用新的数据目录。

## 开发和构建

在 Windows x64、Python 3.12 的独立虚拟环境中执行以下命令。

~~~powershell
python -m pip install -r requirements.txt
python verify.py
python manager.py
python -m PyInstaller --clean --noconfirm --onefile --windowed --name SkillsManager --add-data "index.html;." manager.py
~~~

生成的程序位于 dist。分发时请附带 LICENSE 和 THIRD-PARTY.txt。
