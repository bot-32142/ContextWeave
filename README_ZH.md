**中文** | [English](https://github.com/bot-32142/ContextWeave/blob/master/README.md)

# 语络译（ContextWeave）

**语境感知文档翻译 / Context-aware document translation**

语络译（ContextWeave）是一个能完美保留原文格式，保证术语和翻译风格一致性的**全自动**桌面翻译工具，适合翻译长篇小说、书籍、PDF、扫描文档、漫画和字幕。

[高级文档](https://bot-32142.github.io/ContextWeave/#features-zh) 介绍术语记忆、前文注入、格式保留、CLI 自动化和高级用例。

## 适合谁使用

- 小说、网文和轻小说翻译
- 需要保持名称和术语一致的长书或长文档
- 需要先 OCR 再翻译的扫描书、PDF 和漫画
- 想使用桌面工作流，而不是手动维护提示词的人

## 为什么用语络译

- 可以从源材料自动构建术语表
- 会跨章节和页面持续带入上下文，并把有用摘要随术语表一起提供给翻译模型
- 对原生文本文件保留原始格式
- 文本、EPUB、PDF、扫描页、漫画和字幕可以用同一个应用处理

## 安装

当前桌面版构建没有签名，所以第一次启动时系统可能会弹出安全提示。

### macOS

- 下载最新的 `.dmg`
- 打开后把 `ContextWeave.app` 拖到 `Applications`
- 从 `Applications` 启动 `ContextWeave.app`
- 如果 macOS 因为开发者无法验证而阻止启动，打开 `系统设置` -> `隐私与安全性`
- 在 `安全性` 区域里为 `ContextWeave.app` 点击 `仍要打开`，然后再确认 `打开`

### Windows

- 下载最新的 `.zip`
- 解压到任意目录
- 运行 `ContextWeave.exe`
- 如果 Windows SmartScreen 提示应用无法识别，点击 `更多信息` -> `仍要运行`

<details>
<summary><strong>设置</strong></summary>

### 1. 打开项目首页，然后点击 `设置向导`

这里是项目首页。第一次使用时，直接点 `设置向导` 就行。

![项目首页](https://raw.githubusercontent.com/bot-32142/ContextWeave/master/docs/screenshots/CN/latest_projects_overview.png)

### 2. 选择服务商并填入 API key

设置向导支持 OpenAI、Gemini 和 DeepSeek。要使用推荐的 OpenAI 配置，只勾选 **OpenAI** 即可。向导会用 [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) 处理文本和识别图片内容，用 [GPT-Image-2.6 Sunburst](https://developers.openai.com/api/docs/models/gpt-image-2.6-sunburst) 把译文填回原图。如需自定义兼容 OpenAI API 的端点，请在 `连接` 中配置。

![设置向导服务商选择](https://raw.githubusercontent.com/bot-32142/ContextWeave/master/docs/screenshots/CN/latest_setup_wizard_provider_selection.png)

### 3. 检查工作流配置档案

这个步骤会展示每个流程步骤实际会使用哪个连接和模型。

![工作流配置档案检查](https://raw.githubusercontent.com/bot-32142/ContextWeave/master/docs/screenshots/CN/latest_setup_wizard_workflow_profile_review.png)

`质量优先` 会投入更多推理资源，成本可能很高。`均衡` 适合作为默认选择。`预算优先` 适合优先压低成本。

</details>

## 翻译

### 1. 新建项目

填写项目名、目标语言和工作流配置档案。

![新建项目对话框](https://raw.githubusercontent.com/bot-32142/ContextWeave/master/docs/screenshots/CN/latest_new_project_dialog.png)

### 2. 打开项目工作页

按阅读顺序导入文件，这样术语和上下文才能在整本书里保持一致，然后点击翻译并导出开始翻译。双击文件如果你想手动审查每一步的结果或者修图。

![项目工作页](https://raw.githubusercontent.com/bot-32142/ContextWeave/master/docs/screenshots/CN/latest_project_work_overview.png)

### 3. 可选：导入现成术语翻译

打开 `术语` 页，如果你已经有术语表，就用 `导入术语` 直接导入。最简单的 JSON 形式就是 `{"original": "translated"}`。

![术语总览](https://raw.githubusercontent.com/bot-32142/ContextWeave/master/docs/screenshots/CN/latest_terms_overview.png)

## 示例 EPUB

这个示例 EPUB 是直接从 Project Gutenberg 上的法语《基督山伯爵》第一卷 EPUB [17989](https://www.gutenberg.org/ebooks/17989) 用 `翻译并导出` 一键生成的。模型为 `DeepSeek`。

翻译新书时，建议先用 GPT-6 Luna 试译一章，确认文风和术语符合预期，再翻译全书。

- [基督山伯爵.epub](https://github.com/bot-32142/ContextWeave/raw/master/demo/%E5%9F%BA%E7%9D%A3%E5%B1%B1%E4%BC%AF%E7%88%B5.epub) - 简体中文版，每本成本不到 `18 元人民币`。

## CLI

语络译也包含一个小型 CLI，可用于配置驱动的一次性翻译和基础书库管理。从源码目录运行时使用 `uv run contextweave-cli`；安装成包后使用 `contextweave-cli`。

```bash
contextweave-cli config path
contextweave-cli config init
contextweave-cli config validate

contextweave-cli run ./book.epub --output ./translated/book.epub
contextweave-cli run ./chapter.txt --output ./translated/chapter.txt --json
contextweave-cli run ./episode.srt --output ./translated/episode.srt --no-polish

contextweave-cli books list
contextweave-cli books show BOOK_ID
contextweave-cli books delete BOOK_ID --yes
```

CLI 会依次从 `--config`、`CONTEXTWEAVE_CONFIG`、向上查找最近的 `contextweave.yaml`/`.contextweave.yaml`，以及 `contextweave-cli config path` 显示的平台默认路径读取配置。配置结构与设置界面对应：`connections` 定义服务商端点，`workflow_profiles` 决定每个翻译步骤使用哪条模型路线。建议使用 `api_key_env`，让 API key 留在环境变量中，而不是写入配置文件或任务快照。一次性运行需要跳过润色时可使用 `--no-polish`，这对时间轴敏感的字幕输出很有用。

带注释的起始配置可参考 [docs/examples/contextweave-cli.yaml](https://github.com/bot-32142/ContextWeave/blob/master/docs/examples/contextweave-cli.yaml)。

## 使用前需要知道

- OpenAI 配置使用 GPT-6 Luna（`gpt-6-luna`）完成翻译、润色、术语处理和 OCR 等步骤。也可以搭配使用 DeepSeek 和 Gemini。
- 图像回填默认使用 GPT-Image-2.6 Sunburst（`gpt-image-2.6-sunburst`）。如果想快速预览，可以试试 [GPT-Image-2.6 Flare](https://developers.openai.com/api/docs/models/gpt-image-2.6-flare)（`gpt-image-2.6-flare`）。建议先试几页，确认费用、文字和排版。
- 翻译和润色步骤可以分别配置响应格式。OpenAI 推荐配置使用严格的 JSON Schema，DeepSeek 和 Gemini 使用 JSON 对象模式。在步骤的高级自定义参数中删除 `response_format` 即可省略该参数。
- OCR 不会保留 PDF 和扫描书的原始排版，而是根据识别出的内容重建输出。漫画是例外。
- 如果你希望术语和上下文持续累积，请按阅读顺序导入。
- 由于跨格式测试成本较高，目前样本仍然有限。欢迎报告 bug。

## 支持格式

| 类型 | 导入 | 导出 | 翻译前是否需要 OCR |
| --- | --- | --- | --- |
| 文本 | `.txt`, `.md` | `txt` | 否 |
| PDF | `.pdf` | `epub`, `md` | 是 |
| 扫描书籍 | 图片文件或文件夹 | `epub`, `md` | 是 |
| 漫画 | `.cbz`、图片文件夹 | `cbz` | 是 |
| EPUB | `.epub` | `epub`, `md`, `docx`, `html` | 否，但支持图片 OCR |
| 字幕 | `.srt`, `.vtt`, `.ass`, `.ssa` | `srt`, `vtt`, `ass`, `ssa` | 否 |

## 许可证

ContextWeave 采用 [MIT + No Capture（MITNC-1.1）许可证](LICENSE)公开源代码。许可证第 2 条根据 AI 模型的训练方式和访问限制界定了哪些主体不在授权范围内。

此前按 GPL-3.0-only 发布的版本仍适用该许可证。第三方组件适用各自的许可证。
