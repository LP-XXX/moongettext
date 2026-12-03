# MoonGettext 评审验收记录

## 1. 固定参赛版本与工具链

[公开仓库](https://github.com/LP-XXX/moongettext) · [Apache-2.0 许可证](../LICENSE) · [基线提交](https://github.com/LP-XXX/moongettext/commit/fb030f6c9a3059d5387b1d7fe502037ab168b7ae)

CODE_SHA 为 `fb030f6c9a3059d5387b1d7fe502037ab168b7ae`（`fb030f6`）。本轮开始时 `git rev-parse HEAD` 与此值一致，`git status --short` 输出为空，`git rev-list --count HEAD` 输出 `45`。匿名查询公开仓库的 `refs/heads/main` 也得到同一对象。后续文档提交可从这份记录追溯到受测代码。

实测环境为 Windows x64（`Microsoft Windows NT 10.0.26100.0`），Git 输出 `git version 2.53.0.windows.2`。以下是 `moon version --all` 的完整输出。

```text
moon 0.1.20261126 (ccd306a 2026-11-26) ~\.moon\bin\moon.exe
moonc v1.0.0-rc1+3c0520448 (2026-11-26) ~\.moon\bin\moonc.exe
moonrun 0.1.20261126 (ccd306a 2026-11-26) ~\.moon\bin\moonrun.exe
```

对计分牌传入非法语言参数（`examples/scoreboard -- invalid`），三个后端均退出 2。此版本的 wasm-gc 将应用的 `eprintln` 用法提示写入 stdout；native 和 wasm 将其写入 stderr。

## 2. 基线量化快照

目标顺序为 native / wasm / wasm-gc。查询、变异和测试均为每个目标的计数。下表由本轮重跑和固定提交中的文件清点得到。

| 检查 | 结果 |
| --- | --- |
| Moon 测试 | 三目标各 105/105，失败 0 |
| 目录 | 29 门语言，36 份 PO，140 个 MO 夹具。GNU 目录覆盖 LE、BE、无哈希三种布局 |
| Oracle | 17,612 条 Python 对照 + 34 条 SPEC 策略检查，三目标各 0 差异 |
| 固定种子 20261203 | 3,000 个随机目录，111,772 次查询对照，0 差异 |
| 变异 | 96,000 个随机目录变异 + 286,720 个逐夹具变异，共 382,720 个。三目标接受与拒绝结果一致，0 panic |
| 公共 API | 5 个包，共 22 个显式 `pub fn`（含方法），7 个 `pub struct`、4 个 `pub enum`、4 个 `pub suberror` |

API 按已跟踪的非测试源文件统计，根包、`mo`、`plural`、`fs`、`adapters/moonpug` 分别有 13、1、5、1、2 个公开函数或方法。类型按 MoonBit 声明种类计数，派生及 trait 实现另计。[API 参考](api.md) · [夹具来源](../fixtures/README.md) · [差分与变异方法](oracle-diff.md) · [变更记录](../CHANGELOG.md)

同一 100,000 条消息 MO，每个目标以 8 个新进程交错运行。每格依次列出 native / wasm / wasm-gc。轮 4 行抄录自固定提交的原始报告，用于追溯赛季结果；轮 5 行是本轮重新运行同一基准所得。耗时随宿主负载而变化。[基准方法与轮 4 记录](perf.md)

| 测量批次 | 构建中位数（ms） | 单数命中中位数（ns/次） |
| --- | --- | --- |
| 轮 4 归档 | 143.11 / 133.86 / 89.23 | 1,039.48 / 869.96 / 812.14 |
| 轮 5 复测 | 92.25 / 116.82 / 85.06 | 719.20 / 743.81 / 933.38 |

复测命令（从基线仓库根运行，基准另需 psutil）：

```sh
python scripts/oracle_diff.py --check --target native --target wasm --target wasm-gc
python scripts/fuzz_catalogs.py --seed 20261203 --catalogs 3000
python scripts/mutate_fixtures.py --per-fixture 2048
python scripts/benchmark.py --target native --target wasm --target wasm-gc --runs 8
```

## 3. 外部 moonpug 消费验收

## 4. 干净检出复现
