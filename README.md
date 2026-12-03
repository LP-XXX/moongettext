# moonmo

**零依赖、经 GNU/Python 大规模差分与变异验证的生产级 .mo 只读运行时**

[English](README-en.md)

## 评审摘要

moonmo 是用 MoonBit 实现的 GNU gettext `.mo` 运行时，`LP-XXX/moonmo 0.1.0` 已上架 mooncakes，并通过空目录 `moon add` 消费验证。
与 YanFangNie/moongettext 0.1.1 对拍时，moonmo 在 native 和 wasm-gc 的两种复数查询中均稳定领先，普通查询均由对手稳定领先，自建适配页的整页热渲染未分辨出稳定方向差异。
截至 12 月 3 日 19:55:21（北京时间），轮 7 Q4 因发布 dry-run 门槛阻断，轮 8 已向 MoPress、HexEditor 和 tokencalc-mbt 发出邀约，暂未收到回复，见[封账与对外记录](docs/evidence-index.md)。

| 核对项 | 结果 |
| --- | --- |
| 发布与消费 | `LP-XXX/moonmo 0.1.0`，空目录 `moon add` 消费验证通过 |
| 轮 6 | 四个目标各 107/107；互操作 190/190；真实上游查询零差异 |
| 轮 7 正式计时 | 12/12 格、240 次独立进程启动尝试、0 次失败 |
| 分场景结果 | native、wasm-gc 各自的 `正/零/负` 配对数：两种复数查询各 10/0/0，普通查询 0/0/10，自建适配页整页热渲染 7/0/3 |
| 回本点 | native 普通热查询的反向交叉约 161 次查询（模型估计，实测未确认） |
| 截止状态 | Q4 阻断，公开路径耗时 384.390 秒（6 分 24.390 秒），发布 dry-run 返回 HTTP 409；已向 [MoPress](https://github.com/biyuehu/mopress/issues/3)、[HexEditor](https://github.com/R00TK17/moonbit-HexEditor/issues/2)、[tokencalc-mbt](https://github.com/xy200303/tokencalc-mbt/issues/1) 发出邀约，截至 12 月 3 日 19:55:21（北京时间） 均暂未收到回复。另在 [YanFangNie/moongettext #2 评论](https://github.com/YanFangNie/moongettext/issues/2#issuecomment-7376408526)分享互操作矩阵 |

[证据索引](docs/evidence-index.md) · [干净克隆复验入口](docs/evidence-index.md#轮-7-q4-干净克隆复验)

moonmo 是用纯 MoonBit 独立实现的 GNU gettext 运行时。它从编译好的 MO 字节查询普通、上下文和复数译文。项目用同一组查询与同类实现 `YanFangNie/moongettext` 0.1.1 和 Python GNUTranslations 做了对照。[互操作记录](https://github.com/LP-XXX/moonmo/blob/main/interop/README.md)

Node.js 24 下的 JS 后端正式支持五个公共包：根包、`mo`、`plural`、`fs` 和 `adapters/moonpug`。 [JS 实测与范围](docs/polish6-js.md)

## 评审验收入口

轮 6 参赛 CODE_SHA 为 `0056b627e4c9828c79dff291a16f2212df0377cf`。从含该提交的仓库根目录执行，确保同级目录 `moonmo-eval` 尚不存在。轮 6 在已安装工具链和注册表缓存的机器上测得五步耗时 8.4193 秒。

```text
git clone "." "../moonmo-eval"
cd "../moonmo-eval"
git checkout 0056b62
moon version --all
moon run --target wasm-gc "examples/scoreboard"
```

计分牌应输出以下 12 行非空文本，语种之间各有一个空行。

```text
Scoreboard
Home · 2 goals
Away · 1 goal
Home wins

Tableau des scores
Domicile · 2 buts
Extérieur · 1 but
Victoire à domicile

Výsledková tabule
Domácí · 2 góly
Hosté · 1 gól
Domácí vítězí
```

```sh
moon test --target native
moon test --target wasm
moon test --target wasm-gc
moon test --target js
moon check --deny-warn
moon check --deny-warn --target native
moon check --deny-warn --target wasm
moon check --deny-warn --target wasm-gc
moon fmt --check
```

四个目标测试各 107/107，四次警告检查与格式检查均退出 0。native 测试需 C 工具链。外部 moonpug 消费者在 native、wasm、wasm-gc 各通过 16 条最终渲染断言，包含编译后切换目录。[轮 6 验收记录](docs/polish6-baseline.md)

### 2026 年 12 月赛季实质变更

- 实现纯 MoonBit 的 MO revision 0.0 双字节序读取、独立复数求值和未收录、显式空值、命中译文三路语义。文件适配器与两种 moonpug 回调支持加载文件、固定目录和切换目录。 [b2014f1](https://github.com/LP-XXX/moonmo/commit/b2014f11a09f993b396ca12bcfac17df35042c66)
- 覆盖 29 门语言、36 份 PO、108 个三种布局的 GNU MO 和 32 个合成夹具。每目标 17,612 条 Python 对照和 34 条 SPEC 策略检查均为零差异。 [83655e8](https://github.com/LP-XXX/moonmo/commit/83655e8d4865f344503198bc2dce09dfff1c6ec7)
- 种子 20261203 产生 3,000 个目录、111,772 次查询对照。96,000 个随机变异与 286,720 个逐夹具变异合计 382,720 个，三目标结果一致，零 panic。 [bfdd411](https://github.com/LP-XXX/moonmo/commit/bfdd41114d9330f3de6ef6b3e672516ddfe0053a)
- 优化普通查询热点，并用 100,000 条消息比较三目标。轮 4 的 native / wasm / wasm-gc 构建中位数为 143.11 / 133.86 / 89.23 ms，单数命中为 1,039.48 / 869.96 / 812.14 ns/次。 [710abfa](https://github.com/LP-XXX/moonmo/commit/710abfa7a715da77418eed34165ac32b7cbaf79a) · [983c8e0](https://github.com/LP-XXX/moonmo/commit/983c8e0a30d502e8b2a3e58ebfd972bb98d0a340)
- 交付三个三语应用、演示工具、中英 README、教程、API 参考及贡献指南。三目标测试各 105/105。 [4571719](https://github.com/LP-XXX/moonmo/commit/45717197f904e3d960e782bb33f0459357ff5882) · [fb030f6](https://github.com/LP-XXX/moonmo/commit/fb030f6c9a3059d5387b1d7fe502037ab168b7ae)

[Apache-2.0 许可证](LICENSE) · [第三方声明](THIRD_PARTY_NOTICES.md) · [夹具来源](https://github.com/LP-XXX/moonmo/blob/main/fixtures/README.md)

### 六步验收脚本

安装 MoonBit 工具链，确认 `moon version --all` 可用，且本机具备该工具链构建 Native 目标所需的 C 工具链。本地验收版本为 `moon 0.1.20261126`。取得本仓库源码后，在仓库根目录按平台执行一条命令。Moon 按工作区清单解析 moonpug 和文件适配层的依赖；首次使用这些包时，需要注册表可访问或本机已有包缓存。[MoonBit 安装入口](https://www.moonbitlang.com/download/)

**Windows PowerShell**

```powershell
.\scripts\verify_all.ps1
```

**Linux / macOS 的 Bash，或 Windows 的 Git Bash**

```bash
bash scripts/verify_all.sh
```

| 步骤 | 现场能看到什么 |
| --- | --- |
| 1 | 法语 GNU MO 的两种字节序、revision、条目数、编码和复数公式 |
| 2 | `Ready` 的译文、两种语境下的 `Open`，以及缺失和显式空串的不同结果 |
| 3 | 英、法、俄、波四列复数索引与译文，观察法语的 0 和俄、波两种语言的 21 |
| 4 | 同一个已编译模板先渲染英语，再切换到俄语 |
| 5 | Native 和 wasm-gc 各写一份完整的查询结果，比较原始字节 |
| 6 | 三目标测试及入库黄金断言；检测到 Python 3 时追加实时差分 |

成功时最后一行以 `SUMMARY: 6/6 steps PASS` 开头。没有 Python 时，最后一栏为 `live Oracle: SKIP`。步骤 1–6 使用入库的 MO 和黄金数据，运行时无需调用 msgfmt。两种脚本均已在 Windows 上分别以正常 PATH 和隐藏 Python、msgfmt 的 PATH 验证。

## 文档索引

[评审验收记录](docs/submission-check.md) · [入门教程](docs/tutorial.md) · [API 参考](docs/api.md) · [贡献指南](CONTRIBUTING.md) · [冻结规格](SPEC.md)

## 快速开始与 API

从两个词条开始，依次练习加载、复数、换语言与回退。[入门教程](docs/tutorial.md)

根模块发布包包含根包、`mo` 和 `plural`。`fs` 与 `adapters/moonpug` 各有独立的模块清单。夹具和示例可在源码仓库运行。只看演示可运行 `moon run --target wasm-gc examples/demo`。包在 Mooncakes 上架后，在调用方模块中运行 `moon add LP-XXX/moonmo` 即可添加依赖。使用本地源码时，将本仓库的根模块加入 Moon 工作区，在调用模块的 `moon.mod` 声明 `import { "LP-XXX/moonmo@0.1.0" }`。两种方式都需在调用包的 `moon.pkg` 声明 `import { "LP-XXX/moonmo" }`。以下函数接受调用方提供的法语 MO 字节：

```moonbit
fn menu_label(bytes : Bytes) -> String raise @moonmo.GettextError {
  let cat = @moonmo.Catalog::from_bytes(bytes)
  cat.pgettext("menu", "Open")
}
```

传入 `fixtures/mo/fr_le.mo` 会得到 `Ouvrir la carte`。运行环境能读文件时也可使用 `LP-XXX/moonmo/fs` 的 `load_catalog_from_file(path)`。Wasm 演示在构建时嵌入同一批 MO 字节。[演示源码](https://github.com/LP-XXX/moonmo/blob/main/examples/demo/main.mbt)

| 入口 | 调用约定 |
| --- | --- |
| `Catalog::from_bytes` / `Catalog::empty` | 从 MO 构造只读目录，或创建用于源文回退的空目录 |
| `gettext` / `pgettext` | 按消息 ID，或按上下文与消息 ID 查询，缺失时返回源文 |
| `ngettext` / `npgettext` | 传入单数源文、复数源文和 `UInt64` 数量，上下文版本另传上下文 |
| `try_gettext` / `try_pgettext` | 直接返回 `String?`，可区分未收录和空译文 |
| `try_ngettext_checked` / `try_npgettext_checked` | 只需单数键和数量，可加上下文；求值失败或索引不可用时抛出具体错误 |
| `metadata()` / `plural_rule()` / `len()` | 查看结构化头、编译后的复数规则或目录条目数。条目数包含已存储的元数据头 |
| `mo.parse_mo` / `plural.parse_expr` / `PluralRule::parse` | 单独检查 MO 布局、解析表达式或解析整条复数声明 |
| `make_translator` / `make_switchable_translator` | 将固定目录或可切换的目录引用接到 moonpug 的 `translate` 回调 |

### 三语待办清单

在仓库根目录运行一条命令，同一份清单会依次显示英语、中文和法语。应用从三个内嵌的 GNU MO 读取标题和剩余任务数，任务名称按输入原样显示。

```sh
moon run --target wasm-gc examples/todo
```

也可以选择语言并传入自己的清单。语言参数支持 `en`、`zh`、`fr`，`--done` 后面的任务均标为已完成。只传语言会显示空清单。以下命令输出一项待办和一项已完成，最后一行是 `1 tâche restante`。

```sh
moon run --target native examples/todo -- fr "Relire le texte" --done "Créer le fichier"
```

三种目标都支持相同参数，`--target` 可选 `native`、`wasm` 或 `wasm-gc`。修改示例译文后，可在仓库根目录用 GNU msgfmt 重新生成相应目录，例如 `msgfmt --endianness=little -o examples/todo/locale/fr.mo examples/todo/locale/fr.po`。[应用源码](https://github.com/LP-XXX/moonmo/blob/main/examples/todo/main.mbt)

### 三语足球计分牌

运行下面的命令，同一场 2 比 1 的比赛会依次显示英语、法语、捷克语的比分与胜负。要自行计分，在命令后加上 `-- cs home away away`，每个队名代表该队的一粒进球。只传语言时从 0 比 0 开始。[应用源码](https://github.com/LP-XXX/moonmo/blob/main/examples/scoreboard/main.mbt)

```sh
moon run --target wasm-gc examples/scoreboard
```

### 三语时长换算器

把分钟换算成小时和分钟。默认将 125 分钟依次用英语、中文和法语显示，两个单位各自按数量选取译文。加上 `-- fr 61` 可看到 `Durée · 1 heure · 1 minute`。可选语言为 `en`、`zh`、`fr`，分钟数接受十进制无符号 64 位整数，同一命令支持三个目标。[应用源码](https://github.com/LP-XXX/moonmo/blob/main/examples/duration/main.mbt)

```sh
moon run --target wasm-gc examples/duration
```

### 可运行示例

从仓库根目录执行以下命令。查词工具将译文写到标准输出，查无此键时返回源文。参数有误时退出码为 2，文件读取或目录加载失败时为 1。

```sh
moon run --target native examples/lookup -- fixtures/mo/fr_le.mo Open --context menu
moon run --target wasm examples/wasm
moon run --target wasm-gc examples/wasm
```

第一条输出 `Ouvrir la carte`。后两条在构建时嵌入大端阿拉伯语目录，分别显示数量 0、1、2、3、11、100 对应的六个槽位与译文。

## 架构

箭头表示调用方向。文件适配器和模板适配器都调用根包。根包用 `mo` 校验并读取目录，用 `plural` 构建和求值复数规则。两个底层包彼此独立。

```mermaid
flowchart LR
    accTitle: moonmo 模块依赖
    accDescr: 文件加载器与模板适配器依赖 Catalog，Catalog 依赖二进制读取器和独立复数引擎。
    fs["fs · 文件 → Bytes"] --> catalog
    pug["adapters/moonpug · 翻译回调"] --> catalog
    demo["examples/demo · 嵌入 MO"] --> catalog
    demo --> pug
    catalog["Catalog · 查找与回退"] --> mo["mo · 二进制校验与元数据"]
    catalog --> plural["plural · 词法、语法与求值"]
```

## 测试矩阵与结果

| SPEC §6.1 | 已验证的行为 |
| --- | --- |
| 字节序 | 29 种语言、36 份 PO 的 LE、BE、无哈希文件按相同预期查询 |
| 查询类型 | 四类 API、上下文隔离、单数键命中复数条目 |
| 复数规则 | en/fr/ru/pl 的指定采样点，以及 ar/cs/ja/ko/lt/sl 各 27 个采样点；俄、乌、波、爱尔兰、威尔士、马耳他、冰岛、马其顿语的新夹具各 44 个采样点；图书和天数词条各至少 44 个采样点，布列塔尼语、西语、意语和葡语另测百万边界；运算优先级、三元右结合与短路 |
| 缺失与空译文 | GNU 编译时省略的键、显式空值、空复数槽、元数据键及源文回退 |
| 编码 | UTF-8 多语种、未声明编码时的 ASCII 边界、非法 UTF-8；超过 16 MiB 的目录含 4,096 条消息，每条的复数槽有 1,024 个灯笼 Emoji |
| 异常与边界 | 损坏头、偏移、终止符、排序、字符集、规则和槽位的精确错误；折行元数据、UInt64 上界与有符号适配计数边界 |
| 多目标一致 | native、wasm、wasm-gc 和 Node JS 各通过 107/107 项；Native 与 wasm-gc 的完整 JSON 均为 1,751,652 字节，逐字节相同 |

实时差分覆盖 140 个夹具，每个目标检查 17,646 行，其中 17,612 行以 Python 为语义基准，34 行按 SPEC 的严格策略判定。四个目标各为 0 差异。四目标 MoonBit 测试也逐条核对全部 17,646 行。[夹具及矩阵入口](https://github.com/LP-XXX/moonmo/blob/main/fixtures/README.md) · [差分方法与摘要](docs/oracle-diff.md)

轮 6 未重跑模糊与变异组。轮 5 归档实测中，固定种子 `20261203` 生成 3,000 个随机目录，native、wasm、wasm-gc 各与 Python 对照 111,772 条查询。另有 96,000 个随机变异体和 286,720 个入库夹具变异体，各目标均通过加载、错误分类及成功加载后的查询一致性检查。可用 `python scripts/fuzz_catalogs.py` 和 `python scripts/mutate_fixtures.py` 复现。

## 性能摘要

轮 4 测量中，同一份 100,000 条消息的 MO，每个后端各启动 8 个新进程。Native、wasm、wasm-gc 的构建耗时中位数依次为 **143.11、133.86、89.23 ms**，单数键命中查询依次为 **1,039.48、869.96、812.14 ns/次**。每次进程内采样包含 200,000 次该类查询。机器、计时范围、复现命令及历次测量见[性能记录](docs/perf.md)。

## GNU 与 Python 语义

GNU msgfmt 编译原创 PO，空的未翻译项会从 MO 中消失。MO 若保留了一个长度为零的译文，`try_gettext` 返回 `Some("")`，便捷 API 也返回空串。只有缺失或便捷复数查询遇到求值错误时才回退；源文复数按 `n == 1` 选单数。业务应通过 `metadata()` 查看头字段，空消息 ID 留给原始元数据。

普通查询命中复数条目时，本库按 Python 取 `plural(1)` 的槽位。GNU libintl 取槽 0；自定义规则可能使二者不同。本库在该索引无效或缺槽时尝试槽 0。加载只接受 revision 0.0、UTF-8 或无编码声明的纯 7-bit ASCII。查找以有序原文表为准，带哈希表的文件也经过范围校验。[冻结规格](SPEC.md) · [答辩讲稿](docs/defense-notes.md)

要核验自己的目录，可运行 `python scripts/verify_external_mo.py --mo /path/to/catalog.mo`。若手头是 PO，可用 `--po /path/to/catalog.po`，并按需用 `--msgfmt` 指定 GNU 工具。脚本在临时目录逐项核对，外部翻译资产留在本机。

## 许可证与参考

项目代码和入库的 PO/MO 测试资产采用 Apache-2.0。官方文档散文的许可随内容来源和日期而异，项目只分发原创翻译夹具。上游版本、文件路径和核查决定见来源记录。[LICENSE](LICENSE) · [第三方来源核查](THIRD_PARTY_NOTICES.md)

格式、复数表达式和参考查询行为分别依据 GNU gettext 手册与 Python 标准库；模板接入由实际渲染用例验证。[GNU MO 格式](https://www.gnu.org/software/gettext/manual/html_node/MO-Files.html) · [GNU 复数形式](https://www.gnu.org/software/gettext/manual/html_node/Plural-forms.html) · [Python gettext](https://docs.python.org/3/library/gettext.html) · [moonpug 回调实测](docs/spike-moonpug.md)
