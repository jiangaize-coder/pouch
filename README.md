# session-pack

> 说一句「打包会话」，Agent 就把当前对话打包成 zip 放到桌面，拖给朋友就能分享。

An [Antigravity](https://antigravity.google) skill that exports the **current agent session** into a shareable `.zip` on your Desktop.

## 安装

```bash
git clone https://github.com/jiangaize-coder/session-pack ~/.agents/skills/session-pack
# 或者放到全局目录
git clone https://github.com/jiangaize-coder/session-pack ~/.gemini/config/skills/session-pack
```

只依赖 Python 3 标准库，无需安装任何包。

## 使用

在任意会话里对 Agent 说：

- 「打包会话」/「打包这次 session」/「导出对话」
- "pack session" / "export this chat"

桌面上就会出现 `session-<标题>-<时间>.zip`。

也可以手动运行：

```bash
python3 scripts/pack_session.py                 # 打包最近活跃的会话
python3 scripts/pack_session.py --id <conv-id>  # 打包指定会话
```

| 参数 | 作用 |
|---|---|
| `--no-thinking` | 不导出 Agent 思考过程 |
| `--no-tool-output` | 不导出工具输出 |
| `--no-redact` | 关闭自动脱敏 |
| `--out DIR` | 输出目录（默认 `~/Desktop`） |
| `--name NAME` | 自定义文件名 |

## 压缩包里有什么

```
session-<标题>-<时间>/
├── README.txt   元信息
├── session.md   可读版对话：用户消息、Agent 回复、思考、工具调用与输出
└── raw/         原始会话目录（artifacts、scratch、transcript*.jsonl）
```

## 隐私

默认会自动遮蔽常见密钥（GitHub / OpenAI / AWS / Google API key、Bearer token、私钥、`password=` 等）。
但它不认识你的私人信息——**分享前请自己过一眼 `session.md`**。

## License

MIT
