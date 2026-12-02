# moongettext
MoonGettext - a lightweight GNU gettext (.mo) runtime for MoonBit, Native + Wasm (MoonBit Hackathon 2026 entry)

## Step 0 验证

Windows 上已运行根包与 moonpug 0.2.1 的 native、wasm 和 wasm-gc 测试。适配器约定对负计数返回 `None`，原文由模板回退；显式空译文保留为空串。可从[实测记录](docs/spike-moonpug.md)复现，公共 API 见 [SPEC §3.3–3.4](SPEC.md#33-layer-2根包translation-lookup-engine)。
