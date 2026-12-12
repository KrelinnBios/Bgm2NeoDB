# Bgm2NeoDB

> [!IMPORTANT]
> **本项目已停止维护。** 源代码和[最后一个版本 v1.0.16](https://github.com/KrelinnBios/Bgm2NeoDB/releases/tag/v1.0.16)仍可下载，不再提供新版本、问题修复或兼容性更新。Bangumi 或 NeoDB 的接口变更可能影响现有版本的使用。

<p align="center">
  <strong>迁移 · 本地运行 · 隐私优先</strong><br>
  将 Bangumi 收藏迁移到 NeoDB 的本地网页工具
</p>

<p align="center">
  <img src="https://img.shields.io/badge/%E6%9C%AC%E5%9C%B0%E8%BF%90%E8%A1%8C-127.0.0.1:8765-2f6f73?style=flat-square" alt="本地运行">
  <img src="https://img.shields.io/badge/%E5%B9%B3%E5%8F%B0-%E6%B5%8F%E8%A7%88%E5%99%A8-247344?style=flat-square" alt="浏览器">
  <img src="https://img.shields.io/badge/%E8%AE%B8%E5%8F%AF-MIT-1f5f9c?style=flat-square" alt="MIT License">
</p>

## 项目简介

Bgm2NeoDB 是一个本地网页工具，用于将 Bangumi 收藏迁移到 NeoDB 或兼容实例。程序在本机 `127.0.0.1:8765` 运行，无需部署网站或配置环境变量。
## 功能概览

- 账号连接：通过 Bangumi 个人凭证和 NeoDB OAuth 授权连接，凭证保存在系统凭证库或内存中。
- 收藏扫描：读取 Bangumi 完整收藏数据到本地数据库，支持重新扫描。
- 迁移预览：自动解析 Bangumi 条目到 NeoDB，生成迁移计划与差异对比。
- 批量迁移：高并发处理收藏状态、评分、短评、标签与可见性，按规则合并现有数据。
- 失败处理：在迁移记录中查看失败原因并重试失败条目。
- 暂停恢复：迁移任务可暂停与继续，已完成条目不重复处理。

## 界面预览

<p align="center">
  <img src="docs/screenshots/interface-preview.png" width="80%" alt="Bgm2NeoDB 界面预览">
</p>

## 安装与启动

需要 Python 3.11 或更新版本，推荐 3.12。

### Windows：双击启动

首次使用直接双击项目根目录的 `start.bat`。脚本会自动创建项目专用的虚拟环境并安装依赖，首次运行可能需要等待一段时间。

也可以手动安装（在 PowerShell 里运行）：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

之后双击项目根目录的 `start.bat` 启动，程序会自动打开浏览器。

### 命令行启动

Windows PowerShell：

```powershell
.\.venv\Scripts\python.exe main.py
```

macOS / Linux：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

如果你已经启用了虚拟环境，也可以直接运行：

```bash
python main.py
```

程序启动后会自动打开浏览器；如未打开，手动访问 `127.0.0.1:8765`。

不自动打开浏览器：`python main.py --no-browser`。端口被占用时会提示。

## 使用方式

### 基本流程

1. **连接 Bangumi**：打开 [Bangumi 官方授权凭证页面](https://next.bgm.tv/demo/access-token)，创建 Access Token 并粘贴。
2. **连接 NeoDB**：填写实例地址（默认 `https://neodb.social`），完成 OAuth 授权。
3. **开始自动迁移**：点击“开始自动迁移”，程序会扫描 Bangumi 收藏、匹配条目、写入并回读核对，无需另行确认批量写入。
4. **人工确认**：遇到不确定的匹配时，在条目详情选择候选或按链接导入。
5. **查看结果**：在迁移记录中查看状态、差异和失败原因。

### 自动执行与继续

- 自动匹配优先使用作品来源链接和 Bangumi 官方别名。出现多个版本、重复目标或搜索结果不完整时，保留候选和具体原因，等待人工确认。
- 可在条目详情中重新查找候选并确认目标。人工映射会保存，重新扫描后仍可使用。
- 也可粘贴作品外链，使用“按链接导入”交给 NeoDB 实例解析；后台抓取期间页面最多等待 60 秒。工具不直接创建 NeoDB 条目，未收录作品可通过“在 NeoDB 创建条目”前往创建页面。
- 匹配成功且通过数据检查的条目会写入 NeoDB，即使现有内容一致也会提交写入；只有回读核对一致后才标记成功。快速匹配先处理，暂未解析的条目最后重试。
- 写入或核对失败时暂停整批任务，保留进度与错误原因；处理后点击“继续自动迁移”。已确认成功的条目在继续或重新扫描时不会重复写入。
- NeoDB 授权须在同一浏览器完成，不能复制回调链接；程序重启后需重新发起未完成的授权。

详细规则见 [匹配与恢复设计](docs/RESOLUTION.md)。

## 附录

### 迁移规则详情

| Bangumi | NeoDB |
|---|---|
| 想看 | 想看（wishlist） |
| 看过 | 看过（complete） |
| 在看 | 在看（progress） |
| 搁置 | 在看（progress），不导入 Bangumi 评分 |
| 抛弃 | 抛弃（dropped） |

- 有效评分 `1–10` 原样迁移；`0` 表示未评分。
- **搁置不迁评分**：新收藏不设置评分；NeoDB 已有评分会保留，不会因为迁移被清空。
- 非空短评按原文迁移为短评，替换该作品当前短评；空短评保留 NeoDB 原文。不添加来源文字，也不创建长评。
- 标签去掉首尾空白和空标签后，按不区分大小写的名称去重（如 `WEB` / `Web`），同名时始终以 NeoDB 已有标签的名称为准。没有对应 NeoDB 标签时才使用新标签。
- Bangumi 私密收藏写为私密；如果 NeoDB 原来更私密，不降低它的可见性。无法确认隐私数据时阻止该项。
- 不自动向联邦时间线发布迁移动态。
- 不使用标题模糊搜索，不删除 NeoDB 里的其他收藏。
- 多个 Bangumi 收藏解析到同一 NeoDB 作品时，标记冲突并停止这些条目的自动迁移；在详情中确认目标后，会按当前条目的收藏内容写入。

### 暂停、恢复与重试

- **暂停**：点击上方主按钮“暂停”。停止发起后续操作，已写入但尚未核对的条目保留为待核对状态。
- **继续自动迁移**：先处理未完成的快速条目，最后重试未通过的条目；已确认成功的不重复写入。
- **自动暂停**：写入请求失败、回读核对失败或账号失效时停止，保留当前进度和具体错误。
- **解析仍未通过**：最后一轮重试后保留失败状态，显示剩余数量，不循环重试或误报全部成功。
- **重启**：重新扫描 Bangumi 并开始自动迁移。

### 常见问题

**一直显示正在解析？** 自动迁移的部分条目需要 NeoDB 异步抓取元数据。按链接导入会先提交任务并自动轮询；自动迁移第一轮遇到抓取中或限流会保留待处理状态。

**为什么部分条目迁移较慢？** 未收录的作品需要 NeoDB 实例抓取元数据，耗时通常比已有条目更长。

**提示作品合并或检查后变化？** 自动迁移会暂停。查看条目详情后继续自动迁移，程序会重新读取现有内容；多个 Bangumi 条目对应同一 NeoDB 作品的情况会要求人工确认。

**如何加速？** 程序自动优先处理快速匹配的条目，不等待整批慢条目解析结束才写入。

**安装时找不到依赖？** 检查网络及 Python 版本，或运行 `python -m pip install --index-url https://pypi.org/simple -r requirements.txt`。

NeoDB 自建实例目前需要使用标准 HTTPS 公网域名（443 端口），不支持子路径、内网地址或自签名证书。

### 开发与验证

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check app main.py tests
python -m ruff format --check app main.py tests
```

浏览器界面测试另需 Node.js 24；普通使用无需安装 Node.js：

```bash
npm ci
npx playwright install chromium
npm run test:ui
```

GitHub Actions 会运行 Python 检查和浏览器界面测试。所有自动化测试使用模拟 HTTP 服务，不会修改真实 Bangumi 或 NeoDB 账号。接口依据与核实范围见 [接口文档](docs/API.md)。

主要模块：`auth.py` 负责连接与凭证；`bangumi.py` / `neodb.py` 封装官方接口；`models.py` 处理映射和差异；`database.py` 保存状态；`migrator.py` 执行任务；`routes.py` / `webui/` 负责网页交互。

## 性能与限制

程序采用并发解析（最多 6）和写入（最多 10），快速匹配的条目立即进入写入核对，慢条目最后重试。实际速度取决于：

- **NeoDB 条目覆盖率**：未收录的条目需要请求目标实例实时抓取；本工具不直接创建条目。最后一轮剩余条目共用最多 60 秒的解析等待时间，超时则设为失败。
- **服务端限流**：抓取请求至少间隔 3 秒；收到抓取中或限流响应后，同一来源至少等待 15 秒再查，并尊重服务器的 `Retry-After`。限流仍可能发生，程序会在详情中显示状态。

典型场景：热门作品快（多数已存在），冷门/老旧作品慢（需实时抓取）。普通请求间隔 0.05 秒，不支持的条目（422/404）立即结束该次抓取。解析失败会保留候选与原因。

## 数据存储

项目的 `data/` 目录保存本地记录；两个账号和 NeoDB 实例的不同组合会隔离存放，避免切换账号后用错迁移记录。

```text
data/
├── migration.db                 收藏原文、条目映射、计划与迁移状态
├── migration.log                不含凭证的阶段日志（记录操作成功、失败和状态变化）
└── profiles/<账号组合编号>/      当前账号组合的迁移记录
```

迁移记录含你自己的收藏、短评、标签等个人内容，已在 `.gitignore` 中排除，不要在 GitHub Issue 中直接公开。

程序不会执行删除收藏或自动回滚。迁移记录中的差异和状态用于检查结果，不提供一键回滚功能。

## 隐私与数据

- Bgm2NeoDB 不会要求或保存你的 Bangumi / NeoDB 密码。
- Bangumi 采用官方个人授权凭证方式；NeoDB 使用动态注册的 OAuth 应用与随机、限时、一次性的回调验证。
- 连接成功的凭证优先保存在操作系统凭证库；凭证库不可用时只留在内存，页面会提示重启后需要重新连接。
- 凭证不写入数据库或日志；程序不会把认证头跟随跳转发送到其他实例。
- 本地页面限制 Host，并校验会话、请求来源和防跨站请求凭证。
- "断开"移除本程序本地保存的连接；如需撤销平台授权，还应到对应平台的授权管理页操作。
- 收藏数据和迁移记录保存在本地 `data/` 目录。程序不会将这些数据上传到项目维护者或其他第三方服务器；迁移所需的数据只会发送给用户主动连接的 Bangumi / NeoDB 实例。

## 内容边界

- 本项目为个人迁移工具，与 Bangumi、NeoDB 及各实例运营方无隶属关系。
- 迁移工具仅处理收藏状态、评分、短评、标签与可见性，不迁移日志、长评、目录、人物收藏、角色收藏、好友关系、章节吐槽和其他社交数据。
- 进度目前不写入 NeoDB；可选择导入 Bangumi 的收藏修改时间，默认开启但可关闭。
- 不自动向联邦时间线发布迁移动态，不使用标题模糊搜索，不删除 NeoDB 里的其他收藏。
- 平台数据分别适用对应平台及权利人的条款、隐私政策及权利声明。

## 许可协议

本项目依据 [MIT License](./LICENSE) 发布，允许使用、修改、分发和商业使用，但须保留许可证与版权声明。

第三方软件、平台接口和外部服务不因被本项目引用、访问或展示而自动纳入 MIT 许可；平台返回的用户数据和收藏内容也不属于本项目自身代码，不由本项目以任何方式独占。

## 反馈与贡献

欢迎通过 [GitHub Issue](https://github.com/KrelinnBios/Bgm2NeoDB/issues) 提交使用问题、兼容性问题、迁移规则建议或其他改进建议。
