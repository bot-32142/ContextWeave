**English** | [中文](https://github.com/bot-32142/ContextWeave/blob/master/README_ZH.md)

# ContextWeave

**Context-aware document translation / 语境感知文档翻译**

ContextWeave (语络译) is a fully automatic desktop translation app for long novels, books, PDFs, scanned documents, manga, and subtitles. It aims to preserve source formatting while keeping terminology and translation style consistent across the whole work.

[Advanced documentation](https://bot-32142.github.io/ContextWeave/) covers glossary memory, previous-context injection, format preservation, CLI automation, and advanced use cases.

## Who ContextWeave Is For

- Novel, web novel, and light novel translation
- Long books and documents that need consistent naming and terminology
- Scanned books, PDFs, and manga that need OCR before translation
- People who want a desktop workflow instead of managing prompts by hand

## Why ContextWeave

- Builds a glossary from your source material
- Carries context forward across chapters and pages, with useful summaries injected alongside glossary context
- Preserves original formatting for text-native files
- Handles text, EPUB, PDF, scanned pages, manga, and subtitles in one app

## Install

Current desktop builds are unsigned, so the first launch may show an OS security warning.

### macOS

- Download the latest `.dmg`
- Open it and drag `ContextWeave.app` into `Applications`
- Launch `ContextWeave.app` from `Applications`
- If macOS blocks it because the developer cannot be verified, go to `System Settings` -> `Privacy & Security`
- In the `Security` section, click `Open Anyway` for `ContextWeave.app`, then confirm `Open`

### Windows

- Download the latest `.zip`
- Unzip it anywhere
- Run `ContextWeave.exe`
- If Windows SmartScreen warns that the app is unrecognized, click `More info` -> `Run anyway`

<details>
<summary><strong>Setup</strong></summary>

### 1. Open the projects screen and click `Setup Wizard`

This is the home screen for projects. Use `Setup Wizard` for the quickest first-time setup.

![Projects overview](https://raw.githubusercontent.com/bot-32142/ContextWeave/master/docs/screenshots/EN/latest_projects_overview.png)

### 2. Choose providers and paste API keys

The wizard supports OpenAI, Gemini, and DeepSeek. For the recommended OpenAI profile, select **OpenAI** alone. The wizard uses [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) for text and image understanding, and [GPT-Image-2.6 Sunburst](https://developers.openai.com/api/docs/models/gpt-image-2.6-sunburst) to put translated text back into images. For a custom OpenAI-compatible endpoint, use `Connections`.

![Setup wizard provider selection](https://raw.githubusercontent.com/bot-32142/ContextWeave/master/docs/screenshots/EN/latest_setup_wizard_provider_selection.png)

### 3. Review the workflow profile

The review step shows which connection and model ContextWeave will use for each workflow step.

![Workflow profile review](https://raw.githubusercontent.com/bot-32142/ContextWeave/master/docs/screenshots/EN/latest_setup_wizard_workflow_profile_review.png)

`Quality` spends more for better reasoning and can get very expensive. `Balanced` is the safest default. `Budget` is the cheapest option when you want to minimize cost.

</details>

## Translation

### 1. Create a project

Pick a project name, target language, and workflow profile.

![New project dialog](https://raw.githubusercontent.com/bot-32142/ContextWeave/master/docs/screenshots/EN/latest_new_project_dialog.png)

### 2. Open the project work page

Import files in reading order so terminology and context stay consistent across the whole book, then click `Translate and Export` to start. Double-click a file if you want to inspect each step manually or retouch images.

![Project work page](https://raw.githubusercontent.com/bot-32142/ContextWeave/master/docs/screenshots/EN/latest_project_work_overview.png)

### 3. Optional: import existing term translations

Open `Terms`, then use `Import Terms` if you already have a terminology list you want ContextWeave to reuse. A simple JSON object like `{"original": "translated"}` is enough.

![Terms overview](https://raw.githubusercontent.com/bot-32142/ContextWeave/master/docs/screenshots/EN/latest_terms_overview.png)

## Demo EPUBs

This sample EPUB was generated with `Translate and Export` directly from the French Project Gutenberg EPUB for [The Count of Monte Cristo, Tome I](https://www.gutenberg.org/ebooks/17989), using `DeepSeek`.

For a new book, we recommend trying a chapter with GPT-6 Luna and checking the tone and terminology before translating the rest.

- [The Count of Monte Cristo.epub](https://github.com/bot-32142/ContextWeave/raw/master/demo/The%20Count%20of%20Monte%20Cristo.epub) - English output. Cost: under `$2.5`.

## CLI

ContextWeave also includes a small CLI for config-driven one-shot translation and basic book management. From a source checkout, use `uv run contextweave-cli`; from an installed package, use `contextweave-cli`.

```bash
contextweave-cli config path
contextweave-cli config init
contextweave-cli config validate

contextweave-cli run ./book.epub --output ./translated/book.epub
contextweave-cli run ./chapter.txt --output ./translated/chapter.txt --json
contextweave-cli run ./episode.srt --output ./translated/episode.srt --no-polish
contextweave-cli galgame inspect ./extracted-game --json
contextweave-cli galgame skill --output ./contextweave-galgame-translation
contextweave-cli run ./extracted-game --type galgame --output ./translated-patch --preserve-structure --json

contextweave-cli books list
contextweave-cli books show BOOK_ID
contextweave-cli books delete BOOK_ID --yes
```

The CLI resolves config from `--config`, then `CONTEXTWEAVE_CONFIG`, then the nearest `contextweave.yaml`/`.contextweave.yaml` walking upward, then the platform default shown by `contextweave-cli config path`. The config mirrors the setup UI: `connections` define provider endpoints and `workflow_profiles` route each translation step. Prefer `api_key_env` so API keys stay in environment variables instead of config files or task snapshots. Use `--no-polish` when a one-shot run should skip the polish pass, which can be useful for timing-sensitive subtitle output. Use `--preserve-structure` for patchable galgame/script exports.

For unsupported game engines, convert extracted script text into a supported intermediate format such as ParaTranz JSON or Translator++ `.trans`, then import that file or folder as `--type galgame`. `contextweave-cli galgame skill` writes a Codex/OpenAI-style skill file with this workflow for external extractor agents.

A commented starting point is available at [docs/examples/contextweave-cli.yaml](https://github.com/bot-32142/ContextWeave/blob/master/docs/examples/contextweave-cli.yaml).

## What To Know Before Using ContextWeave

- For translation, polishing, glossary work, and OCR, the OpenAI profile uses GPT-6 Luna (`gpt-6-luna`). You can also pair DeepSeek with Gemini.
- For image editing, the default OpenAI model is GPT-Image-2.6 Sunburst (`gpt-image-2.6-sunburst`). For faster previews, try [GPT-Image-2.6 Flare](https://developers.openai.com/api/docs/models/gpt-image-2.6-flare) (`gpt-image-2.6-flare`). Test a few pages first to check costs, lettering, and layout.
- Translation response formatting is configurable per workflow step. Recommended OpenAI translation and polish steps use strict JSON Schema output; DeepSeek and Gemini use JSON object mode. Removing `response_format` from a step's advanced custom parameters omits it from API requests.
- OCR does not preserve original layout for PDFs and scanned books. It rebuilds from content instead. Manga is the exception.
- Import in reading order if you want the glossary and context to build correctly.
- Samples are still limited because testing across formats is expensive. Bug reports are very welcome.

## Supported Formats

| Type | Import | Export | OCR needed before translation? |
| --- | --- | --- | --- |
| Text | `.txt`, `.md` | `txt` | No |
| PDF | `.pdf` | `epub`, `md` | Yes |
| Scanned book | image files or folders | `epub`, `md` | Yes |
| Manga | `.cbz`, image folders | `cbz` | Yes |
| EPUB | `.epub` | `epub`, `md`, `docx`, `html` | No, but image OCR is supported |
| Subtitle | `.srt`, `.vtt`, `.ass`, `.ssa` | `srt`, `vtt`, `ass`, `ssa` | No |
| Galgame | `.rpy`, `.ks`, RPG Maker MV/MZ JSON, MTool JSON, Translator++ `.trans`, VNText JSON, ParaTranz JSON, TPP/Translator++ `.xlsx`, Wolf RPG `.xlsx` | `txt`, preserve-structure folder | No |

## License

ContextWeave is distributed under the [MIT + No Capture License (MITNC-1.1)](LICENSE), a source-available license. Section 2 defines the exclusions based on AI training and access practices.

Earlier versions distributed under GPL-3.0-only remain under that license. Third-party components retain their respective licenses.
