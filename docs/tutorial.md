# 从两个词条开始使用 moonmo

在本仓库的干净克隆根目录打开 Bash（Windows 可用 Git Bash），按顺序执行。需要 MoonBit 和 Native C 工具链。工作区首次解析依赖时需要可访问的注册表或已有包缓存。下面的预期输出只列程序的标准输出。

## 1. 准备一份最小法语目录

待办示例的 `fr.po` 除了 UTF-8 和复数规则头，只有两个词条：标题 `Checklist` 和带占位符的剩余任务数。先把它和已由 GNU msgfmt 编译的 `fr.mo` 复制到练习目录。这个目录放在已有的 `examples/lookup` 模块下，可以直接使用它声明的文件适配器依赖。

```bash
mkdir -p examples/lookup/lesson/locale
cp examples/todo/locale/fr.{po,mo} examples/lookup/lesson/locale/
grep '^msgid' examples/lookup/lesson/locale/fr.po
```

```text
msgid ""
msgid "Checklist"
msgid "{n} task left"
msgid_plural "{n} tasks left"
```

第一项是目录头。如果想重新编译译文，安装 GNU gettext 后可执行下面这一条。成功时没有标准输出。直接使用上一步复制的 MO 也能完成后续练习。

```bash
msgfmt --endianness=little -o examples/lookup/lesson/locale/fr.mo examples/lookup/lesson/locale/fr.po
```

## 2. 加载 MO 并查询普通译文

创建一个 Native 可执行包。`load_catalog_from_file` 读入字节并调用核心的 `Catalog::from_bytes`。练习对已知文件使用 `try!`，应用若接收用户提供的文件，可以像查词示例一样捕获加载错误。所有运行命令的当前目录都是仓库根目录。[查词示例](https://github.com/LP-XXX/moonmo/blob/main/examples/lookup/main.mbt)

```bash
cat > examples/lookup/lesson/moon.pkg <<'EOF'
import {
  "LP-XXX/moonmo/fs",
}
pkgtype(kind: "executable")
EOF
cat > examples/lookup/lesson/main.mbt <<'EOF'
fn main {
  let cat = try! @fs.load_catalog_from_file("examples/lookup/lesson/locale/fr.mo")
  println(cat.gettext("Checklist"))
}
EOF
moon run --target native examples/lookup/lesson
```

```text
Liste de tâches
```

## 3. 让目录选择单复数

将入口替换为下面的循环。`ngettext` 接受单数键、复数源文以及数量，返回选中的翻译。`{n}` 是这份 PO 约定的占位符，由应用替换。法语头部使用 `plural=(n > 1)`，因此 0 和 1 选同一个槽。

```bash
cat > examples/lookup/lesson/main.mbt <<'EOF'
fn main {
  let cat = try! @fs.load_catalog_from_file("examples/lookup/lesson/locale/fr.mo")
  for n in [0, 1, 2] {
    let label = cat.ngettext("{n} task left", "{n} tasks left", n.to_uint64())
    println(label.replace(old="{n}", new=n.to_string()))
  }
}
EOF
moon run --target native examples/lookup/lesson
```

```text
0 tâche restante
1 tâche restante
2 tâches restantes
```

## 4. 在同一进程里切换语言

加入英文目录，按用户选择的语言换用对应的 Catalog。下面用固定顺序模拟连续两次选择。同一条查询在两种语言下都会取数量 0，可以看到复数规则也随目录切换。

```bash
cp examples/todo/locale/en.mo examples/lookup/lesson/locale/
cat > examples/lookup/lesson/main.mbt <<'EOF'
fn main {
  for lang in ["fr", "en"] {
    let path = "examples/lookup/lesson/locale/" + lang + ".mo"
    let cat = try! @fs.load_catalog_from_file(path)
    println(cat.gettext("Checklist"))
    println(cat.ngettext("{n} task left", "{n} tasks left", 0).replace(old="{n}", new="0"))
  }
}
EOF
moon run --target native examples/lookup/lesson
```

```text
Liste de tâches
0 tâche restante
Checklist
0 tasks left
```

## 5. 观察缺失翻译如何回退

法语目录里没有 `Archive` 和 `file`。`gettext` 返回原文，`ngettext` 对缺失项在数量等于 1 时返回单数源文。因此，同一份法语目录对缺失项在数量 0 时返回英文复数。要单独判断是否命中，可使用 `try_gettext`，缺失时返回 `None`。

```bash
cat > examples/lookup/lesson/main.mbt <<'EOF'
fn main {
  let cat = try! @fs.load_catalog_from_file("examples/lookup/lesson/locale/fr.mo")
  println(cat.gettext("Archive"))
  for n in [0, 1, 2] {
    println(n.to_string() + " " + cat.ngettext("file", "files", n.to_uint64()))
  }
}
EOF
moon run --target native examples/lookup/lesson
```

```text
Archive
0 files
1 file
2 files
```
