---
name: pouch
description: 一键把当前 Agent 会话（session）打包成 zip 放到桌面，方便拖拽分享。用户说「一小袋」「装一小袋」「pouch」「打包会话」「打包 session」「导出会话」「把这次对话打包」「pack session」「export session」时立即使用。
---

# pouch（一小袋）

把**当前会话**打包成桌面上的一个 zip。

## 执行（一步到位，不要追问）

```bash
python3 ~/.agents/skills/pouch/scripts/pack_session.py --id <当前 Conversation ID>
```

- `<当前 Conversation ID>`：取系统提示里的 Conversation ID（或 Artifact Directory 路径最后一段）。拿不到就省略 `--id`，脚本会自动选最近活跃的会话。
- 脚本输出一行 JSON，`zip` 字段就是桌面上的文件路径。把路径告诉用户即可（可用 `open -R <zip>` 在访达中定位）。

## 可选参数（用户明确要求时才加）

| 参数 | 作用 |
|---|---|
| `--no-thinking` | 不导出 Agent 思考过程 |
| `--no-tool-output` | 不导出工具输出（更精简） |
| `--no-redact` | 不脱敏（默认会自动遮蔽 token / API key / 私钥） |
| `--out DIR` | 输出目录，默认 `~/Desktop` |
| `--name NAME` | 自定义 zip 文件名 |

## 压缩包内容

```
session-<标题>-<时间>/
├── README.txt      元信息
├── session.md      可读版对话记录（用户/Agent/工具调用）
└── raw/            原始会话目录（artifacts、scratch、transcript*.jsonl）
```

## 注意

- 默认脱敏只覆盖常见密钥格式；分享前提醒用户：对话里若有私人信息，自己再过一眼 `session.md`。
- 打包时刚好进行中的这一步可能还没落盘，属正常。
