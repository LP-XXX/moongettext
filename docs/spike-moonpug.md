# moonpug 翻译回调实测

2026-12-03 在 Windows x64 上运行。根模块 `LP-XXX/moonmo` 只使用标准库。独立模块 [moonpug_check](https://github.com/LP-XXX/moonmo/tree/main/spikes/moonpug_check) 使用 `moon add moonbitstack/moonpug` 安装了 0.2.1。以下结果来自 [探针源码](https://github.com/LP-XXX/moonmo/blob/main/spikes/moonpug_check/translate_test.mbt) 的实际渲染和断言。

## 环境与复现

工具链来自 [MoonBit 官方 Windows 安装程序](https://www.moonbitlang.com/download/)。`moon --version` 输出的版本如下。

```text
moon    0.1.20261126 (ccd306a 2026-11-26)
moonc   v1.0.0-rc1+3c0520448 (2026-11-26)
moonrun 0.1.20261126 (ccd306a 2026-11-26)
```

`moon test --help` 列出 wasm、wasm-gc、js、native、llvm、all。本次实际执行下表中的三个目标。此版本拒绝解析旧模块清单 `moon.mod.json`，根模块由 `moon fmt` 迁移到 `moon.mod`。首次安装 Spike 时解析到 moonmd、moonucd、moondate 各 0.2.1，moonbase、moonjson 各 0.5.1，moonbitlang/x 0.5.7。

从仓库根目录运行以下命令。Spike 会打印回调列表、桩返回值和渲染文本，并断言每个结果。

```sh
moon test --target native
moon test --target wasm
moon test --target wasm-gc
cd spikes/moonpug_check
moon update
moon test --target native
moon test --target wasm
moon test --target wasm-gc
```

## Q1 · 可选计数

普通块 `{% trans %}Hello{% endtrans %}` 调用一次，参数为 `("Hello", None, None)`，回调返回 `None` 时输出 `Hello`。复数探针使用同一份模板：

```jinja
{% trans 'shop' count=n %}{{ count }} item{% pluralize %}{{ count }} items{% endtrans %}
```

| n | 实收 (msg, ctx, count)，每次仅一条 | 返回 None 后的输出 |
|---:|---|---|
| 0 | `("%(count)s item", Some("shop"), Some(0))` | `0 items` |
| 1 | `("%(count)s item", Some("shop"), Some(1))` | `1 item` |
| 2 | `("%(count)s item", Some("shop"), Some(2))` | `2 items` |
| -1 | `("%(count)s item", Some("shop"), Some(-1))` | `-1 items` |

**分支 A。** 数量类型为有符号 `Int32?`。适配器只将非负数转为核心的 `UInt64`；负数返回 `None`，让模板保留其原文选择和原始计数。

## Q2 · 上下文、复数与原文键

上表同时验证了上下文与复数。块把插值改写为 `%(count)s` 后，将单数原文传入一次。复数体保存在模板中。另用四个全局函数连续渲染，传入 `n=2`，回调均返回 `None`：

| 模板调用 | 实收参数 | 输出 |
|---|---|---|
| `gettext('item')` | `("item", None, None)` | `item` |
| `pgettext('shop','item')` | `("item", Some("shop"), None)` | `item` |
| `ngettext('item','items',n)` | `("item", None, Some(2))` | `items` |
| `npgettext('shop','item','items',n)` | `("item", Some("shop"), Some(2))` | `items` |

**分支 A。** 严格复数查找保留 `try_ngettext_checked(msgid, n)` 和 `try_npgettext_checked(ctx, msgid, n)`。适配器直接使用收到的键；MO 按首个 NUL 前的字节前缀查找。

## Q3 · 缺失、显式空译文与翻译命中

| 桩回调返回值 | 普通 Hello | 复数块 n=1 | 复数块 n=2 |
|---|---|---|---|
| `None` | `Hello` | `1 item` | `2 items` |
| `Some("")` | `""` | `""` | `""` |
| `Some("译文")` | `译文` | `译文` | `译文` |

**分支 A。** `moonpug` 负责未命中的原文回退与插值。适配器传递严格查找的可选结果，保留显式空串命中。

## Q4 · domain

实测 `{% trans domain='billing' %}{{ domain }}{% endtrans %}`，回调收到 `("%(domain)s", None, None)`，返回 `None` 后输出 `billing`。`domain` 在这里是普通插值变量。已检查 `Env::new`、`Call::translate`、`Parser::parse_trans` 和四个 gettext 全局函数，0.2.1 没有翻译域参数。**分支 A**，v1 的翻译器绑定单个目录，不引入域注册表。

## Q5 · 复用 Env 与切换目录

用两个仅含键 `Hi` 的映射充当目录，避免在 Step 0 提前实现核心。模板为 `{% trans %}Hi{% endtrans %}`。

| 路径 | 实际操作 | 连续输出 |
|---|---|---|
| 同一 Env、同一已编译 Template | 捕获 `Ref`，先 render，再将 `active.val` 指向中文目录，再 render | `Hello` → `你好`；两次均收到键 `Hi` |
| 重建 Env | 两次各用绑定固定目录的新 Env 编译同一源串并 render | `Hello` → `你好` |

**分支 A。** Env 维护可变的注册表和编译模板缓存，翻译回调在构造时给定，公开 API 没有替换回调的 setter。普通渲染每次会进入回调，故可在闭包中读取当前目录。此测试使用默认缓存配置；应用主动缓存输出（如提供 cache 的 `{% once %}` 块）属于另一条路径。

## Q6 · 编译与运行

| Windows 目标 | 根包骨架测试 | Spike 集成测试 | 退出码（根 / Spike） |
|---|---:|---:|---|
| native | 1/1 | 5/5 | 0 / 0 |
| wasm | 1/1 | 5/5 | 0 / 0 |
| wasm-gc | 1/1 | 5/5 | 0 / 0 |

**分支 A。** 三目标得到表中相同的回调与渲染结果。后续模板演示可覆盖三目标。真实 MO 解析、真实 Catalog 与跨目标演示的验收归后续里程碑。

## 上游源码定位

以下路径相对于 Spike 的 `.mooncakes/moonbitstack/moonpug/src/`，对应 [moonpug 0.2.1](https://mooncakes.io/docs/moonbitstack/moonpug@0.2.1)。

- `pkg.generated.mbti` 和 `spec/pkg.generated.mbti` 给出 `Env::new`、`Template::render_values` 和 `Call::translate` 的公开签名。
- `syntax/parse.mbt` 的 `Parser::parse_trans`、`trans_block` 解析上下文、变量和复数体。仅含复数体时保留计数表达式。
- `run_markup.mbt` 的 `Run::trans` 选择源文本、调用翻译回调并插值。`spec/value.mbt` 的 `Value::index` 定义模板块的计数转换；Q1 覆盖所列四个 Int32 值。
- `defaults/globals.mbt` 的 `global_gettext`、`global_pgettext`、`global_ngettext`、`global_npgettext` 是函数调用路径。
- `env.mbt`、`template.mbt` 与 `spec/call.mbt` 分别定义环境状态、模板渲染及回调转发。
