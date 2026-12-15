# Skills Manager | 技能管理中心

Windows x64 · 简体中文 · MIT · v1.3.0

[下载 Windows 免安装版](https://github.com/Hsilent7/skills-manager/releases/latest) · [历史版本](https://github.com/Hsilent7/skills-manager/releases)

在自己的电脑上浏览 Codex 技能，按名称、用途或路径搜索，收藏常用工具。个人技能可切换启用状态、备份、恢复或卸载。系统技能、插件缓存和外部链接只读。扫描结果不等于当前会话加载列表。

## 开始使用

升级前请先在旧版侧栏点击「退出服务」。下载并解压 Windows ZIP，双击 SkillsManager.exe，无需安装 Python。程序在默认浏览器打开 http://127.0.0.1:18764 ，只监听本机。关闭标签页后服务继续运行，退出服务后请重新启动 EXE。本版本未做代码签名。

## v1.3.0 功能

- **导入技能**　粘贴 GitHub 地址，选择默认目录或其他已有的本地文件夹，可记住位置。后台显示下载进度和校验结果。更新、备份和恢复使用实际路径。
- **技能文件夹**　添加单个技能或其上级目录。移除目录仅停止管理。首页默认显示可管理的技能。
- **AI 平台**　检测常见应用入口，勾选确认后导入。可以自定义启动路径、网页和技能目录。默认每次询问使用哪个平台。
- **跨平台共享**　通过 Windows 目录联接共享文件，修改会同步到原目录。目标软件需要支持本地技能。关联成功不代表已加载或已安装脚本依赖。也可以复制路径指令或导出 ZIP。
- **备份中心**　移入回收站后可恢复。永久删除只清除选中的版本，无法撤销。

## 文件和权限

- 扫描当前用户的 .codex/skills、.agents/skills 和 .codex/plugins/cache。插件仅展示最近修改的缓存版本。
- 启停修改 .codex/config.toml 并保留上一份 config.toml.manager-bak，重启 Codex 生效。
- 备份及来源记录在 %LOCALAPPDATA%/SkillsManager，收藏保存在浏览器。卸载前自动备份。恢复只还原技能目录，不恢复开关和依赖。备份可能包含个人资料，请勿公开分享。
- 导入优先使用 curl 下载官方 ZIP，备用下载及检查更新需要 Git for Windows。输入公开仓库网址或含 SKILL.md 的 /tree/main/目录 网址。仅支持不含斜杠的分支名。只导入可信技能，附加依赖需另行安装。仅本工具导入的技能记录版本，检查更新比较整个远程分支提交。更新会替换本地文件。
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

