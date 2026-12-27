# Skills Manager 开发指南

本文件适用于整个仓库。面向用户的说明见 [README.md](README.md)，版本核对、已知问题和下一步工作见 [PROJECT_STATUS.md](PROJECT_STATUS.md)。

## 开始工作

1. 查看 `git status --short --branch`、`git remote -v` 和 `git log -1 --oneline`。区分工作区、已提交代码和 GitHub 发布标签。保留已有修改，避免把打包目录或宣传素材一起暂存。
2. 阅读本次涉及的 `manager.py`、`index.html`、`verify.py` 和相关测试。检查版本时以 `APP_VERSION`、[发布记录](https://github.com/Hsilent7/skills-manager/releases) 和对应标签源码为准。旧 ZIP、目录名和本地 HEAD 都可能与正在运行的版本不同。
3. 使用 Windows x64、Python 3.12 和项目虚拟环境。桌面窗口需要 Microsoft Edge WebView2 Runtime。首次创建环境可运行以下 PowerShell 命令，已有环境时直接使用其中的解释器。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe verify.py
.\.venv\Scripts\python.exe manager.py
```

若 `py` 找不到 3.12，用该版本的 `python.exe` 绝对路径执行第一条命令。项目依赖 `tomllib` 和 Windows 的 `Path.is_junction()`。

## 代码导航

| 位置 | 职责 |
| --- | --- |
| `manager.py` 末尾 | Werkzeug 在回环地址启动 Flask，pywebview 用 Edge Chromium 加载首页。关闭窗口后在 `finally` 中停止服务。 |
| `secure()`、`page()`、`api()`、`run()` | 首页注入会话密钥。前端向 `/api` 发送 JSON，`a` 是操作名，`id` 指定目标，`url` 可为字符串或参数对象。导出返回 ZIP。 |
| `scan()`、`meta()`、`folders()`、`library()` | 解析 SKILL.md 的 YAML 头部，按路径生成 ID，区分个人、独立库、外部、系统、插件与链接。 |
| `platform_api()`、`profiles()`、`doubao()` | 检测和配置 AI 平台。`doubao()` 也处理其他平台的目录联接。 |
| `market_api()`、`fetch()`、`app_update_api()` | 分别处理市场查询、技能下载及更新、管理中心自身更新。三者的来源与校验方式不同。 |
| `index.html` | 单文件 HTML、CSS 和原生 JavaScript。跟踪一次操作可从按钮、`act()` 或专用处理函数进入 `api()`，再查看后端同名操作。 |
| `assets/skills-manager.svg`、`assets/skills-manager.ico` | 前者用于侧栏和页面图标，后者包含多个分辨率，用于 EXE 和 pywebview 窗口。更换标志时同步更新。 |

## 修改约定

- 界面和错误提示使用简体中文。保持现有接口和数据格式，小范围修改，不顺带重排整份文件。来自技能、路径、仓库及用户输入的文本使用 `textContent` 或 `esc()`。
- 保持服务仅监听 `127.0.0.1`，保留 Host、Origin、X-Key 校验。不要把会话密钥、用户技能、平台设置或备份写入仓库。
- `install`、`check`、`update` 通过后台线程运行，前端用 `status` 轮询。涉及替换或删除的确认应在提交请求前完成。维护 `lock` 和 `job_lock` 的既有顺序。
- 在后端重新核对可编辑范围、路径和链接状态。系统与插件技能只读，仅移除有本程序记录且目标一致的联接。更新、编辑和覆盖恢复前保留备份，编辑保留 ETag 检查。避免直接覆写用户配置。
- 持久数据保存在 `%LOCALAPPDATA%\SkillsManager`。修改技能 ID、目录布局或配置格式时，检查旧来源、组合、关联、备份和 WebView2 偏好的兼容性。

## 验证与交付

### 提交前的隐私检查

- 在 [GitHub 邮箱设置](https://github.com/settings/emails) 找到自己的隐私邮箱。使用 `git config --local user.email "你的隐私邮箱"`，不要填写真实联系邮箱。没有其他钩子的克隆可运行 `git config --local core.hooksPath .githooks`，已有钩子时将检查合并到现有流程。
- 本仓库的提交前钩子检查作者、提交者及暂存内容。使用能明确设置提交身份的 Git 客户端。发布前检查待推送提交的作者与提交者均为隐私邮箱，避免由未核实身份的工具代为创建提交。
- 运行 `python privacy_check.py` 和 `python -m unittest discover -s tests`。打包脚本会再次检查发布输入，仅引入指定的图标文件。规则扫描无法识别所有隐私信息，上传截图前需人工核对。

### 版本和测试

- 开发版与正式版共用 `manager.py` 的 `APP_VERSION`。以 GitHub 最新正式版为基线，日常开发沿用该版本，准备新发布时统一递增。临时构建用目录或提交号区分，历史试验包的数字不参与排序。
- 运行 `.\.venv\Scripts\python.exe verify.py`。测试应先把 `manager.home` 和 `manager.data` 指向临时目录，再调用 Flask 测试客户端。不要在用户的真实技能或 Codex 配置上做写入测试。
- 修改前端动作时运行 `node --test tests/actions.test.js`。只用 Node 内置模块，桌面用户无需安装 Node。涉及窗口、文件选择器或目录联接时，再用隔离的测试数据验证 Windows 行为。
- 检查 `git diff --check`、`git diff` 和未跟踪文件。记录已验证范围与剩余风险。变更功能时同步 README 和项目状态。
- 使用 `python build_release.py` 生成 Windows 版本信息、EXE、发布 ZIP 和摘要。保留 webview、图标、assets 和 index.html 的打包参数。发布前同步程序版本、`docs/release-<版本>.md`、README、工作流、标签和附件名，核对许可证和 SHA-256。历史发布工作流按文件路径触发，新版本应使用新的工作流文件。
