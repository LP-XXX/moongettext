# 互操作轮验收记录

本地参赛 CODE_SHA 为 `0056b627e4c9828c79dff291a16f2212df0377cf`。此提交含全部实质改动，共 53 个提交。轮 6 文档冻结后共 54 个提交。起点 `8a69742` 有 50 个提交，父提交为 `456b90d`。改名 CI Run 47053450865 的 success 状态沿用任务书历史记录。本轮执行本地复验。

| 阶段 | 提交 | 实测 |
| --- | --- | --- |
| Q1 互操作 | `c905eac` | 两份原创 PO、19 条独立查询。两个生产者各自在 moonmo、Yan、Python 得到 57/57、19/19、19/19，共 6/6 格、190/190。三个真实项目的七份目录共 76 条查询，三目标各 0 差异。上游筛选及校验用时 152.584 秒。第三方译文正文入库 0 字节。[来源与抽样](../interop/README.md) |
| Q2 公开行为 | `a539bfd` | 四问审计完整，三类缺口，增强两条既有断言，新增两个测试。三目标由 105/105 增至 107/107。[审计与反例](polish6-malformed.md) |
| Q3 JS | `0056b62` | Node 24 五个公共包 78/78，JS 工作区 107/107。实跑四类查询，Node 与 native 的完整输出逐字节一致。[环境、首错与修复](polish6-js.md) |

## 固定提交的七项复验

1. native、wasm、wasm-gc、Node JS 各 107/107。默认与原三目标 `moon check --deny-warn` 以及 `moon fmt --check` 均通过。
2. 每个目标通过 17,612 条 Python GNUTranslations 对照和 34 条 SPEC 策略检查，均为 0 差异。主夹具目录覆盖 29 门语言、36 PO / 140 MO；`interop/` 为 2 PO / 0 MO；示例另有 9 PO / 9 MO。整仓跟踪合计 47 PO / 149 MO。
3. 重跑六格矩阵及真实上游回归。Sphinx、Spyder、Django 的七份 MO 逐件匹配来源哈希。四条输出流（Python 加三目标）的 SHA-256 全部一致。[脱敏摘要](../interop/upstream/SUMMARY.json)
4. 从空目录运行下方五条命令，用时 8.4193 秒。完整 stdout 与文档预期的 12 行非空文本、两处分隔空行及结尾换行逐字一致。统一 LF 后的 UTF-8 SHA-256 为 `65cf24de0b3d32aa1a0e10121169c09a592a882a2313bb1c80c8ebff38e8f13b`。
5. 第二份独立克隆的子进程 PATH 中查找 python、python3、msgfmt 均失败，GCC 15.2.0 可用。`moon check` 与 native、wasm、wasm-gc 各 107/107 均退出 0。
6. 仓外消费者使用本地克隆的 git archive 导出与 [评审记录第 3 节](submission-check.md) 的四个文件，实际解析 moonpug 0.2.1。法语、俄语 MO 与固定检出字节一致。每个目标（native、wasm、wasm-gc）各通过 3/3 个消费者测试，渲染断言为 7 + 7 + 2 = 16，各自的消费者完整工作区 107/107。
7. 核对仓内 Git 提交引用、Markdown 本地链接和现行数字。旧赛季结果保留历史归属。轮 5 的 3,000 个目录、111,772 次查询与 382,720 个变异属历史记录；本轮核心解析与查询代码未变更。轮 5 原始五命令耗时为 3.3671 **秒**。最终文档提交后的计时、引用分母和干净状态记录在执行日志。

## 本地五命令复现

从外部空目录运行。第一条命令的源目录须含固定提交，计时使用本机现有注册表缓存。

```text
git clone "C:/Users/Administrator/moongettext" "moonmo-eval"
cd "moonmo-eval"
git checkout 0056b62
moon version --all
moon run --target wasm-gc "examples/scoreboard"
```

完整预期输出见[中文参赛入口](../README.md)与[英文参赛入口](../README-en.md)。

## 轮 7 准入

两库在相同 MO、相同查询序列下的输出一致。真实页面全文仍需在两个库上执行并比较完整输出摘要。正式性能计时留待两项证据齐备。发布由用户后续独立安排。
