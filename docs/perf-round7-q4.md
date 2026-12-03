# 轮 7 Q4 独立复验与封账

**封账结论为阻断。** 公开复验在 384.390 秒内完成 12/12 格，正式数据重算差异为 0，页面和回归检查通过。发布 dry-run 的本地模块和解包校验均通过，注册中心对版本 `0.1.0` 返回 `409 Conflict`，导致必过的退出码门槛未满足。最后全绿基线为 `94b209a`。[正式报告](perf-round7.md)

## 干净克隆的公开复验

2026-12-03 北京时间 19:00:57 至 19:07:21，在从本地仓库新建的独立克隆上依次执行公开入口。克隆检出提交 `5cc4ee9972b1d56fd8be790ecd778b4fd0e6b060`，包含正式采集提交 `25a39d0`，初始工作区干净。四条 Python 命令的墙钟总时间为 **384.390 秒（6 分 24.390 秒）**，包含依赖解析、构建和采样。创建克隆用时 0.706 秒，记录检出版本用时 0.051 秒，两项均在计时前完成。回归与审计在计时结束后执行。[公开入口](../bench/README.md)

| 步骤 | 墙钟秒 | 退出码 |
| --- | ---: | ---: |
| `check-inputs`，校验冻结输入和驱动 | 0.546 | 0 |
| `summarize --raw bench/results/raw.jsonl --check-report docs/perf-round7.md`，重算正式表 | 0.235 | 0 |
| `verify-page --backends native,wasm-gc`，新建构建并重渲染 | 38.626 | 0 |
| `rerun --profile 10min --backends native,wasm-gc`，执行冻结负载 | 344.981 | 0 |
| **公开路径合计** | **384.390** | **0 / 0 / 0 / 0** |

环境为 Windows 11 x64，Moon 和 moonrun 0.1.20261126 (ccd306a)，moonc v1.0.0-rc1+3c0520448，Python 3.13.5，Git for Windows 2.53.0，Node.js v24.15.0。PATH 中可用 GCC 15.2.0。克隆起点的根目录和 `bench/` 均无 `_build` 或 `.mooncakes`。主机已有 Moon 全局注册表索引与依赖缓存，构建日志显示使用缓存依赖，采样阶段复用前一步生成的构建产物。采样前后的电源方案均为平衡方案。

两个后端各覆盖六格，每格 10/10 对，共 120 个相邻配对、240 次独立进程启动，失败 0。负载采集本身用时 343.051 秒。新原始数据保存在克隆的 `bench/_build/perf7-verification/replication-m322u90o/raw.jsonl`，SHA-256 为 `f8be0c3b65e1ff3820648faf307f07ab1606fe40df5ba9582e49badf9826eab9`。[十分钟档覆盖清单](../bench/results/profile.json)

| 冻结负载 | native 正 / 零 / 负 | wasm-gc 正 / 零 / 负 |
| --- | ---: | ---: |
| `load_simple` | 2 / 0 / 8 | 3 / 0 / 7 |
| `load_complex` | 1 / 0 / 9 | 1 / 0 / 9 |
| `query_plain` | 0 / 0 / 10 | 1 / 0 / 9 |
| `query_plural_simple` | 10 / 0 / 0 | 10 / 0 / 0 |
| `query_plural_complex` | 10 / 0 / 0 | 10 / 0 / 0 |
| `page_render` | 9 / 0 / 1 | 9 / 0 / 1 |

加载差沿用 moonmo 减 Yan，热查询及页面差沿用 Yan 减 moonmo。普通查询与两种复数查询在两个后端均复现原来的稳定方向。两后端整页本次各为 9/10 对偏向 moonmo，正式采样各为 7/10。native 的两种加载也有跨过 9/10 门槛的变化，简单目录从 10/10 降至 8/10，复杂目录从 8/10 升至 9/10。稳定阈值按各次采样单独判定。[方向判定规则](../bench/PROTOCOL.md)

## 重算、页面与回归

- 冻结输入检查通过。正式 `raw.jsonl` 的 SHA-256 与采集记录一致，重算的主矩阵、吞吐、首查诊断、交叉点与页面五张表共 32 行，逐字比对差异 **0**。独立数值检查覆盖主矩阵及吞吐表的 18 行、192 个字段，数字冲突 **0**。采集墙钟、CPU 快照、最低校准时长和交叉点进程数与正式证据一致。[正式原始数据](../bench/results/raw.jsonl) · [正式采集记录](../bench/results/collection.json)
- 重渲染的 `native-moonmo.html`、`native-yan.html`、`wasm-gc-moonmo.html`、`wasm-gc-yan.html` 各为 357 个 UTF-8 字节，四份全文分别与归档原件逐字节一致。全文 SHA-256 均为 `ac5d277ef584644983113293177a34e1b7f5640be31a0166423b31833de631e5`，轨迹 SHA-256 均为 `2b96cd16645f8a5d2bc1a8d7558222bd14ca21859a3c4b66bc2cbf3a9850dba1`。两项摘要、回调计数和完整清单均与报告对应项一致。[四路页面证据](../bench/evidence/page-final/page.json)
- `git diff 94b209a..HEAD -- catalog.mbt errors.mbt mo plural fs adapters moon.mod` 输出为空。根模块打包清单和生成 ZIP 的成员均验证了 `.moonignore` 对 `bench/` 和轮 7 报告的排除规则。
- 仓内离线审计的本地提交 SHA 有效率为 **100%**，仓内相对链接及 Markdown 锚点断链 **0**。审计范围为克隆中可解析的 Git 引用与仓内链接。[审计脚本](../bench/audit.py)

| 检查 | 实际结果 |
| --- | --- |
| `moon test --target native` | 107/107，退出码 0 |
| `moon test --target wasm` | 107/107，退出码 0 |
| `moon test --target wasm-gc` | 107/107，退出码 0 |
| Node.js 24 的 JS 工作区 | 构建成功，单测 107/107，退出码 0 |
| JS 五个公开包 | 根包 3/3、`mo` 20/20、`plural` 46/46、`fs` 2/2、`adapters/moonpug` 7/7，合计 78/78 |
| 四目标 Oracle | 各 17,646 行，差异 0，退出码 0 |
| `moon publish --dry-run` | 本地及解包后 `moon check` 通过。注册中心返回 HTTP 409，Windows 进程退出码 4294967295（`0xFFFFFFFF`，按有符号解释为 −1） |

发布 dry-run 原始错误中的关键信息为 `Server status: 409 Conflict`，原因为提交校验的 `0.1.0` 与注册中心已有版本重复。发布门槛按固定版本的实测退出码判定。

## 三档判定

克隆中未找到 `NEON-ROUND7.md`。下表依据本次任务书的必过条件、仓内冻结协议的页面上限以及十分钟清单记录的 600 秒门槛。此次公开复验满足清单的 A 档计时和覆盖条件。自建适配页使轮 7 性能实验的页面验收上限为 PARTIAL。发布 dry-run 退出码非零，故 **Q4 整体为阻断**。[冻结协议](../bench/PROTOCOL.md) · [档位清单](../bench/results/profile.json)

| 档位 | 判定条件 | 本次 |
| --- | --- | --- |
| 通过 | 公开路径在 600 秒内跑完全矩阵，所有必过检查通过，页面满足上游官方示例口径 | 计时和覆盖满足，页面及 dry-run 门槛未满足 |
| 部分通过（PARTIAL） | 必过检查通过，冻结的自建页面限制整轮验收等级 | 四路自建页验证通过，dry-run 门槛未满足 |
| 阻断 | 出现正确性阻断，或必过复验检查失败 | **命中**。dry-run 返回 HTTP 409，最后全绿基线为 `94b209a` |
