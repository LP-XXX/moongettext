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

受测 CODE_SHA 为 `fb030f6c9a3059d5387b1d7fe502037ab168b7ae`。消费者自己的工作区引入 `moongettext@0.1.0`、`moongettext/adapters/moonpug@0.1.0`，从本机已有的 Moon 注册表包缓存解析 `moonbitstack/moonpug@0.2.1`。已检查实际解析的模块版本。模板测试只调用公开接口，私有接口调用数为 0。[Moon 工作区配置](https://docs.moonbitlang.com/en/latest/toolchain/moon/module.html#dependency-management)

在仓外空目录执行以下准备步骤。`baseline` 是固定提交的只读检出，`moongettext-dep-fb030f6` 是 Git 从该提交原样导出的编译输入。分开这两个目录可保留只读证据，也给 Moon 的嵌入规则提供输出位置。

```sh
git clone https://github.com/LP-XXX/moongettext.git baseline
git -C baseline checkout --detach fb030f6
git -C baseline archive --format=tar -o ../source.tar HEAD
mkdir moongettext-dep-fb030f6
tar -xf source.tar -C moongettext-dep-fb030f6
mkdir consumer
cd consumer
cp ../baseline/fixtures/mo/fr_le.mo .
cp ../baseline/fixtures/mo/ru_le.mo .
```

将以下四个文件保存到 `consumer/`。两个 MO 文件由消费者自己的 `:embed --binary` 规则嵌入。

**moon.work**

```text
members = [".", "../moongettext-dep-fb030f6", "../moongettext-dep-fb030f6/adapters/moonpug"]
```

**moon.mod**

```text
name = "judge/consumer"
version = "0.1.0"

import {
  "moongettext@0.1.0",
  "moongettext/adapters/moonpug@0.1.0",
  "moonbitstack/moonpug@0.2.1",
}
```

**moon.pkg**

```text
import {
  "moongettext",
  "moongettext/adapters/moonpug" @adapter,
  "moonbitstack/moonpug" @pug,
} for "test"

rule(name: "embed-fr", command: ":embed --binary --name fr -i $input -o $output")
dev_build(rule: "embed-fr", input: "fr_le.mo", output: "fr_generated_test.mbt")
rule(name: "embed-ru", command: ":embed --binary --name ru -i $input -o $output")
dev_build(rule: "embed-ru", input: "ru_le.mo", output: "ru_generated_test.mbt")
```

**consumer_test.mbt**

```moonbit
fn fixed(bytes : Bytes, expected : Array[String]) -> Unit raise {
  let cat = @moongettext.Catalog::from_bytes(bytes)
  let env = @pug.Env::new(translate=@adapter.make_translator(cat))
  let sources = [
    "{% trans %}Ready{% endtrans %}",
    "{% trans 'menu' %}Open{% endtrans %}",
    "{% trans %}Untranslated{% endtrans %}",
  ]
  for i, source in sources {
    assert_eq(env.compile(source[:], format=@pug.text).render_values({}), expected[i])
  }
  let lamps = env.compile("{% trans count=n %}lamp{% pluralize %}lamps{% endtrans %}", format=@pug.text)
  for i, n in [0L, 1L, 2L, 5L] {
    assert_eq(lamps.render_values({ "n": Int(n) }), expected[3 + i])
  }
}

test "French catalog" {
  fixed(fr, ["Lanterne prête 🏮", "Ouvrir la carte", "Untranslated", "lanterne", "lanterne", "lanternes", "lanternes"])
}

test "Russian catalog" {
  fixed(ru, ["Фонарь готов 🏮", "Открыть карту", "Untranslated", "фонарей", "фонарь", "фонаря", "фонарей"])
}

test "switch catalogs after compiling" {
  let active = Ref(@moongettext.Catalog::from_bytes(fr))
  let env = @pug.Env::new(translate=@adapter.make_switchable_translator(active))
  let ready = env.compile("{% trans %}Ready{% endtrans %}", format=@pug.text)
  assert_eq(ready.render_values({}), "Lanterne prête 🏮")
  active.val = @moongettext.Catalog::from_bytes(ru)
  assert_eq(ready.render_values({}), "Фонарь готов 🏮")
}
```

同一组模板按顺序断言 Ready、menu/Open、未收录的 Untranslated，以及灯笼数量 0、1、2、5；各语言的逐字期望值见测试数组。再对同一已编译模板切换法语和俄语各渲染一次。每目标共 16 条最终文本断言（7 + 7 + 2）。

在 `consumer/` 下运行下表命令，将 TARGET 依次替换为第一列。无包参数时 Moon 也运行工作区成员的测试；带 `.` 的命令单独核对消费者的三个具名测试。

| TARGET | `moon test --target TARGET` 通过/总数 | `moon test . --target TARGET` 通过/总数 | 两次退出码 |
| --- | --- | --- | --- |
| native | 105/105 | 3/3 | 0 / 0 |
| wasm | 105/105 | 3/3 | 0 / 0 |
| wasm-gc | 105/105 | 3/3 | 0 / 0 |

直接以干净检出作为工作区成员的试跑同样通过。适配器的 `../../fixtures` 路径能正确解析；全工作区测试会在成员目录产生 53 个被 Git 忽略的嵌入输出。只运行消费者包也会生成适配器自身的测试嵌入文件。两种情况下均无需手工改动依赖源码。

上面的原样导出流程另从空目录实跑。只读检出在运行前后的文件集合和全部 299 个文件的 SHA-256 完全一致（排除 Git 管理目录）；`git -C baseline status --porcelain` 和 `git -C baseline diff` 输出均为空。编译输入目录的 299 个原始文件也逐一比对一致，新增的 53 个文件均为 Moon 生成物。

## 4. 干净检出复现
