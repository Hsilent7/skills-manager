# Skills Manager 项目状态

当前版本为 [v1.6.0](https://github.com/Hsilent7/skills-manager/releases/tag/v1.6.0)，上一个发布版本为 [v1.5.0](https://github.com/Hsilent7/skills-manager/tree/v1.5.0)。开发入口见 [AGENTS.md](AGENTS.md)，面向用户的变更见 [发布说明](docs/release-1.6.0.md)。

## 发布流程

- 版本号来自 `manager.py` 的 `APP_VERSION`。运行 `python build_release.py` 时，脚本将相同版本写入 Windows 文件属性和 ZIP 文件名。
- [v1.6.0 工作流](.github/workflows/release-1.6.0.yml) 在 Windows x64 上运行 Python 与 Node 测试，打包后创建草稿。两个附件的 SHA-256 都通过校验后才会公开发布。
- 正式附件为 `SkillsManager-Desktop-1.6.0-win-x64.zip` 和 `SHA256SUMS.txt`。ZIP 根目录包含 `SkillsManager.exe`、快速指南、README、更新说明和许可文件。自动更新依赖此目录布局及 GitHub 提供的附件摘要。

## 已有功能

| 模块 | 可用范围 |
| --- | --- |
| Windows 桌面 | pywebview + WebView2 独立窗口，Flask 服务监听 `127.0.0.1:18765`。关闭窗口停止服务。 |
| 本地技能库 | 独立库、已有目录、Codex 个人技能、系统及插件只读扫描，支持搜索、收藏、同名提示、启用与禁用个人技能。 |
| 技能市场 | 精选条目、GitHub 关键词及名称变体搜索、指定仓库浏览、后台导入、按来源检查与更新。 |
| AI 平台 | 目录建议、自动检测、手动配置、启动入口、任务指令、ZIP 导出和多选关联。平台能否加载技能取决于客户端。 |
| 编辑与恢复 | 编辑 SKILL.md、检测文件冲突、保存前备份、历史版本、回收站、恢复与永久删除。备份比较只比较 SKILL.md。 |
| 技能组合 | 保存、编辑和删除技能清单。平台管理仍需手动勾选技能。 |
| 管理中心更新 | 手动检查 GitHub Releases、查看说明。打包版可在确认后下载并校验摘要，保留旧 EXE 的 `.previous` 副本。 |

## 数据位置

以 `%LOCALAPPDATA%\SkillsManager` 为根。外部文件夹保留原位。

| 路径 | 内容 |
| --- | --- |
| `skills\`、`folders.json` | 独立技能库、外部目录登记 |
| `<技能 ID>.json`、`skill-sets.json` | GitHub 来源及提交、组合清单。技能 ID 从路径生成，移动后会改变。 |
| `platforms.json`、`<平台 ID>-links\` | 平台配置及联接记录 |
| `backups\<备份 ID>\` | 技能副本、原路径 `target` 和可选的回收站标记 `removed` |
| `desktop-webview\` | WebView2 配置，含收藏、平台偏好和默认安装位置等本地存储 |

Codex 个人技能开关另写入 `%USERPROFILE%\.codex\config.toml`，修改已有配置前保留同目录的 `config.toml.manager-bak`。

## v1.6.0 变更

- 更新应用图标，侧栏与页面使用 SVG，Windows 程序和桌面窗口使用 16–256 像素的多尺寸 ICO。打包时按 README 同时指定图标和资源目录。
- 重新分组侧栏，统一卡片、弹窗和技能市场样式。增加紧凑列表视图，使用 WebView2 本地存储的 `skillLayout` 记住选择。搜索框按 Enter 可搜索 GitHub，切换关键词后忽略过期结果。
- 修复备份比较读取旧文件时的编码名错误。此前点击「比较说明」会返回 HTTP 400。加入中文、UTF-8 BOM、回收站、恢复后内容一致和过期 ETag 的回归检查。
- 修复「更新」在进入后台任务前跳过确认的问题。取消时保留详情窗口，不提交请求。「检查更新」仍可直接执行。
- 对齐 README 与桌面版操作、监听端口和构建参数，修正 Desktop-README 标题，补充开发指南。忽略版本化的本地打包目录，保留磁盘上的文件。

### 验证记录

- Windows x64、Python 3.12.14 独立虚拟环境。`pip check` 与 `verify.py` 均通过。
- Node.js 24 执行 `node --test tests/actions.test.js`，7 项通过。覆盖更新、移除和恢复的确认与取消，以及检查更新的调用顺序。使用模拟弹窗和 API。
- 使用 Edge 和模拟数据检查卡片、列表、搜索、收藏、技能市场、备份及弹窗。在 784 × 521 的内容区域检查最小窗口布局，使用长名称检查列表不同宽度下的横向溢出。
- PyInstaller 单文件试打包通过，输出位于 `dist\v1.6.0\SkillsManager.exe`。核对内嵌页面、SVG、ICO 和 10 个 EXE 图标资源与源文件一致。用临时用户目录启动，确认窗口有图标，列表只返回测试技能，退出服务后进程退出码为 0。
- 尚未实测真实 GitHub 下载、EXE 自替换、跨平台联接和完整桌面点击流程。

## 下一步建议

1. **补齐发布前测试。** 用模拟 GitHub 响应覆盖限流、缺少摘要、摘要不匹配和更新失败。用临时目录验证联接冲突、解除联接后原文件保留、已关联技能禁止移除。
2. **改善技能市场。** 搜索已按完整仓库名判断安装状态，后续需测试快速切换仓库时的详情请求，防止旧结果出现在新弹窗中。
3. **让组合直接用于平台管理。** 选择组合时仅预选可关联项，列出已失效或同名占用项，经用户确认后再创建联接。
