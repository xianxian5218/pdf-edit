# PDF Edit

English · [简体中文](README.zh-CN.md) · **[Download pdf-edit.zip](https://github.com/xianxian5218/pdf-edit/releases/latest/download/pdf-edit.zip)** · [Setup guide](docs/guide.md) · [Releases](https://github.com/xianxian5218/pdf-edit/releases)

Edit an existing PDF with a request in English or Chinese. PDF Edit runs a Python helper in your agent's environment, checks the intended changes and writes a new file. It works as an [Agent Skill](https://agentskills.io/specification) or as a standalone CLI.

> Move the workshop to June 18, 2026. Change 松林会议室 to 竹影会议室 and put 已更新 in green at the bottom right. Leave the time and table lines alone. Save a copy.

| [Original PDF](examples/sample.pdf) | Result from the [example plan](examples/changes.json) |
| :---: | :---: |
| ![Workshop on June 15 in 松林会议室](docs/before.png) | ![Workshop on June 18 in 竹影会议室, marked 已更新](docs/after.png) |

## Install once

Choose **pdf-edit.zip** from the release assets. It contains a single `pdf-edit/` folder. GitHub's automatic source archive adds a version suffix. If you use that archive, run the installer from its root or rename the folder to `pdf-edit` before copying it.

| Agent | Installation | First request |
| --- | --- | --- |
| [Claude web](https://support.claude.com/en/articles/12512180-use-skills-in-claude) | Upload the unopened ZIP under **Plugins → Add → Upload plugin**. Enable the skill and code execution. | Attach a PDF and say “Use pdf-edit to…” |
| [Codex](https://developers.openai.com/codex/skills/) | Extract and run `python install.py codex --user --with-deps` from inside the folder. | `$pdf-edit` followed by the request |
| [Claude Code](https://code.claude.com/docs/en/skills) | Extract and run `python install.py claude --user --with-deps` from inside the folder. | `/pdf-edit` followed by the request |
| Other Agent Skills hosts | Copy the folder into the configured skills directory and make Python available to the agent. | Ask the host to use `pdf-edit` |

The runtime needs **Python 3.10+** with pip and the pinned PyMuPDF wheel. Use `py -3` on Windows or `python3` on macOS/Linux if needed. The initial setup may download the dependency. Importing a skill alone does not give a host permission to execute code. See [manual installation, offline setup and troubleshooting](docs/guide.md).

## Try it without an agent

From the extracted folder, run these commands once. Use fresh output paths for each run.

```sh
python scripts/pdf_edit.py setup
python scripts/pdf_edit.py apply examples/sample.pdf examples/changes.json --dry-run
python scripts/pdf_edit.py apply examples/sample.pdf examples/changes.json -o updated.pdf
python scripts/pdf_edit.py render updated.pdf -o preview
```

Compare `preview/page-0001.png` with the image on the right. The source file still shows June 15. A dry run executes the plan in memory and reports the matching pages and rectangles.

## What can I change?

| Task | Example request |
| --- | --- |
| Replace, erase or highlight selectable text | “On page 2 only, change 2026-06-15 to 2026-06-18. Stop if there is more than one match.” |
| Add text, watermarks or images | “Put a light gray DRAFT in the bottom margin of each page. Keep clear of page numbers.” |
| Extract, reorder, rotate or delete pages | “Keep pages 4, 1 and 2 in that order. Rotate the new first page clockwise by 90°.” |
| Merge files | “Append the first two pages of appendix.pdf and check the final page count.” |

See the [walkthrough](docs/guide.md) and [JSON operation reference](references/operations.md). Existing outputs are never overwritten. Each plan step uses the page numbers produced by the previous step.

## Limits and privacy

- Replace short, horizontal, selectable text within one font span. Font substitution may affect appearance and reading order. There is no scan OCR or paragraph reflow. Check rendered pages, especially for scanned backgrounds and watermarks.
- This tool does not provide secure redaction. It rejects detected forms, pending redactions, signature flags and encrypted or restricted inputs for editing. Recheck bookmarks and links after reorganizing pages.
- Editing commands do not upload files. A cloud host may still receive attachments and tool output. Review plans and file paths before running them. Keep sensitive inputs out of public issues.

## Development

Run `python -B tests/test_cli.py -v` after setup. Run `python -B build.py` from the source tree to build a ZIP and SHA-256 checksum in `dist/`. Please include a synthetic input and the smallest failing plan with bug reports.

[AGPL-3.0-only](LICENSE) · [PyMuPDF licensing](https://pypi.org/project/PyMuPDF/1.27.2.3/#licensing). The runtime dependency is installed separately.
