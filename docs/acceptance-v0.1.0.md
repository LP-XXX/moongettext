# v0.1.0 本地冷启动验收记录

2026-12-03 在 Windows 上从本地仓库用 `git clone --no-local` 建立独立克隆。验收对象为 `8bd37f1`（完成 #19 的源码和 README）。两个计时样本启动前均无 `_build` 和 `.mooncakes`，Git 工作区干净。机器保留已安装的 MoonBit、Native 编译环境与用户级 Moon 包缓存。计时从执行验收命令到退出，不含安装工具链或克隆。

| 独立克隆 | README 命令 | 环境 | 耗时 | 结果 |
| --- | --- | --- | ---: | --- |
| PowerShell | `.\scripts\verify_all.ps1` | 可调用 Python 3 | 23.47 秒 | 六步通过，实时 Oracle 通过，退出 0 |
| Git Bash | `bash scripts/verify_all.sh` | 在运行脚本的 shell 中逐个确认 python、python3、msgfmt 均不可发现 | 18.11 秒 | 六步通过，实时 Oracle 显示 SKIP，退出 0 |

两个计时样本结束后，`git status --porcelain` 均为空。#18 另在开发工作区验证了 PowerShell 的无 Python 路径和 Bash 的实时 Oracle 路径。

## 六步观测结果

| 步骤 | 两个冷启动克隆的实测输出 |
| --- | --- |
| 1. 加载 | 法语 LE 和 BE 均为 revision 0.0、6 个条目、UTF-8，复数规则均为 `nplurals=2; plural=(n > 1);` |
| 2. 消息 | `Ready` 得到 `Lanterne prête 🏮`；menu / Open 和 status / Open 分别得到 `Ouvrir la carte` 和 `Carte ouverte`。缺失返回 None 并回退，blank 命中 Some("") |
| 3. 复数 | 0 在英语取槽 1、法语取槽 0。21 在俄语取槽 0（фонарь），波兰语取槽 2（latarni） |
| 4. 模板 | 同一模板依次输出 `Lantern ready 🏮 \| lanterns` 和 `Фонарь готов 🏮 \| фонаря` |
| 5. 双目标 | Native 和 wasm-gc 均写出 792 行、82,609 字节，逐字节比较通过 |
| 6. 套件与参考实现 | native、wasm、wasm-gc 各 70/70。PowerShell 样本实时检查 47 个夹具，758 行 Python 对照加 34 行 SPEC 策略，Native 和 wasm-gc 各 0 差异；Git Bash 样本通过入库黄金断言 |

独立运行 `python scripts/compare_targets.py` 得到输出文件 SHA-256 `f193cf9f48e0735d30d3cc071c123b0e5cdf207550f67d83e05bf919eb10be6b`。外部黑盒另外核对了 Sphinx 法语 MO 的 840 个编译条目、12 次复数查询，以及临时编译的原创波兰语 PO 的 6 个条目、24 次复数查询。

## 交接

本次范围是本地提交和 annotated tag。推送及 GitHub Actions 的三目标结果待参赛者安排。赛事材料由参赛者核对报名表、项目申报书、参赛群昵称，以及提交给评委的公开仓库与版本链接。
