# Node.js 后端验证

2026-12-03 北京时间 15:53:10 在 `a539bfd` 开始探测。至 16:00:02 完成构建、适配、四类实跑与原三目标回归，共 6 分 52 秒。Windows 11 x64 build 26100，Moon/moonrun 0.1.20261126 (ccd306a)，moonc v1.0.0-rc1+3c0520448，Node v24.15.0。采用默认 debug 构建。

工作区 16 个包分别构建成功。有测试的 11 个包共 107/107。五个公开支持包分别为根包 3/3、`mo` 20/20、`plural` 46/46、`fs` 2/2、`adapters/moonpug` 7/7，共 78/78。其余有测试的包为 fixtures 11、fixtures/malformed 13、duration 1、scoreboard 2、todo 1、fs/oracle 1。examples/demo、examples/lookup、examples/wasm、fs/mutations、fs/benchmark 仅验证构建。正式 JS 支持限于 Node.js 24 上的五个公共包；浏览器与示例 CLI 不在声明内。

首次执行 `moon run --target js "fs/oracle"` 并传入正确的两个路径时，在 `fs/oracle/main.mbt` 退出 1，首错为 `$PanicError: expected fixture directory and output file`。Node 的 `process.argv` 同时包含解释器和脚本名。私有 oracle 工具按目标检查参数前缀长度，仍严格要求两个用户参数。公开库代码没有改动。

| 实跑行为 | 证据 |
| --- | --- |
| 普通 gettext | 770 行 |
| 复数 ngettext | 8,032 行 |
| 上下文 pgettext / npgettext | 550 / 8,032 行 |
| 缺失与错误 | 查询流包含缺失原文回退，140 个加载结果内有 26 次预期拒绝，另有 8 个 checked 查询错误结果 |

轮 6 在 `0056b62` 上直接以 Node 执行编译得到的 oracle JS，并将同一夹具交给 native。两份输出均为 17,646 行、1,752,624 字节，逐字节相同，SHA-256 为 `b6205701e8ac1cff6a3daad5617ec386c3759c14d49a13d1fa54cc9834c74250`。四个目标又分别通过 107/107，且 17,612 条 Python 对照和 34 条策略检查全部通过。四项准入条件均已满足。CI 配置为 JS 指定 Node 24，执行构建、单测及差分。原三目标保留种子与变异检查。本轮只做本地验收。

```text
moon build --target js
moon test --target js
python "scripts/oracle_diff.py" --check --target native --target wasm --target wasm-gc --target js
```
