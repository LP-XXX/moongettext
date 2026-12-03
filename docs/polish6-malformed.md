# 畸形输入与公开查询审计

审计对象为冻结的 [SPEC v1.1](../SPEC.md) 与 Q1 提交 `c905eac` 的公开入口。主差分的 34 条策略行核对受控分歧与错误类别。MoonBit 公开测试另外负责错误载荷与回退字符串的精确值。

| 四问 | SPEC 条款 | 公开测试与审计结论 |
| --- | --- | --- |
| 加载还是查询时失败 | §2.3 A/B、§3.2–3.3、§4.2 | 已充分覆盖。[畸形目录测试](https://github.com/LP-XXX/moonmo/blob/main/fixtures/malformed/malformed_test.mbt) 的 `magic and all unsupported revisions`、`64-bit ranges on original, translation and hash tables`、`translation terminator byte is checked` 等断言格式损坏在加载时报错。编码、坏复数声明与深度上限也在加载时检查。合法表达式遇到除零、非法索引或槽缺失的用例先成功加载，再调用 checked API 取得具体错误。缺少复数声明采用默认规则。 |
| 错误变体和字段 | §4.1–4.2 | 存在缺口，已补齐。[公开加载测试](https://github.com/LP-XXX/moonmo/blob/main/fixtures/malformed/malformed_test.mbt) 的 `invalid plural declarations and syntax fail during catalog loading` 仅断言了部分字段。用现有原创样本精确检查 `MalformedPluralHeader.reason` 和 `UnexpectedToken.expected`，与已校验的原始头、实际 token、位置一起定位问题。字段属于公开契约，英文措辞记录本实现的诊断。 |
| 上下文回退是否保留调用者原文 | §2.3 C、§3.3、§4.1、§6.1 | 存在缺口，已补齐。[三种布局的既有测试](https://github.com/LP-XXX/moonmo/blob/main/fixtures/queries_test.mbt) `context hits, misses and plural slot selection in three layouts` 已检查未命中时的原文。[带上下文的新增用例](https://github.com/LP-XXX/moonmo/blob/main/fixtures/query_errors_test.mbt) `contextual empty hits and checked failures preserve the public source form` 直接核对空译文命中的 `Some("")`、便捷返回的空串、以及求值出错时不带上下文前缀的单复数原文。缺槽时的未拼接 msgid 已在畸形测试中精确核对。 |
| 便捷 API、文件加载和模板适配器 | §3.3–3.4、§5.3 Q3、§6.1 | 存在缺口，已补齐。[根目录旧测试](../catalog_test.mbt) `empty catalog and zero-row MO fall back on every lookup` 只检查了普通 gettext。[文件测试](https://github.com/LP-XXX/moonmo/blob/main/fs/fs_test.mbt) `file and catalog errors remain distinguishable` 区分缺文件的 IoError 与空文件的 TruncatedHeader(0)。[适配器新增测试](https://github.com/LP-XXX/moonmo/blob/main/adapters/moonpug/adapter_test.mbt) `empty catalogs return caller source forms and both callbacks return None` 在两种空目录上验证其余便捷方法与两种回调工厂。直接断言 None 能发现被相同渲染结果掩盖的 Some(原文)。既有适配器用例已覆盖负数、显式空命中、checked 错误与切换目录。 |

共选定三类缺口，增强两条诊断字段断言，新增两个具名用例。仓外分别将两个诊断字段替换为无关文本，旧畸形子包测试均为 13/13，增强后的两个反例均为 12/13，退出码 2。正式工作树三目标各由 105/105 增至 107/107。每目标 17,612 条 GNUTranslations 对照与 34 条策略检查均为零差异。运行时解析、求值和查询实现无变动。3,000 个种子目录、111,772 次查询与 382,720 次变异引用轮 5 验收记录，本轮未重跑这三组数据。
