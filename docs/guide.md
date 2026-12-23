# Install and use PDF Edit

[README](../README.md) · [简体中文](guide.zh-CN.md) · [Operation reference](../references/operations.md)

## 1. Choose where PDF Edit runs

**Claude web.** Download the release asset `pdf-edit.zip` and leave it zipped. In [Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude), open **Plugins → Add → Upload plugin**. If your account still shows Customize, use **Customize → Skills → + → Create skill → Upload a skill**. Select the ZIP, enable PDF Edit, and confirm that the workspace permits code execution and dependency installation. Start a new conversation. Upload [sample.pdf](../examples/sample.pdf) as a document and try the prompt in section 3. Installing Python on your laptop does not change a cloud workspace.

**Codex or Claude Code.** Extract the ZIP. Open a terminal inside the folder containing `SKILL.md` and `install.py`. Check `python --version` for 3.10 or newer. If your executable is `python3` or `py -3`, substitute it in every command. Run one line for your host.

```sh
python install.py codex --user --with-deps
python install.py claude --user --with-deps
```

The installer prints the destination. Reopen your agent session in a trusted project. The following paths are also valid for manual installation. Copy the whole folder, including `scripts/` and `references/`. The last two components must be `pdf-edit/SKILL.md`.

| Scope | [Codex](https://developers.openai.com/codex/skills/) | [Claude Code](https://code.claude.com/docs/en/skills) |
| --- | --- | --- |
| Personal | `~/.agents/skills/pdf-edit/` | `~/.claude/skills/pdf-edit/` |
| One project | `.agents/skills/pdf-edit/` | `.claude/skills/pdf-edit/` |

For project-only installation, run the installer **from the project root**, omit `--user`, and pass the path to the extracted installer. For example, if the skill is a sibling folder, run `python ../pdf-edit/install.py codex --with-deps`. On Windows, `~` denotes your user folder, typically `%USERPROFILE%`.

**Other hosts.** Choose the actual directory your agent scans, for example `python install.py custom --skills-dir "./my-harness/skills" --with-deps`. The installer appends `pdf-edit` exactly once. The host needs to load SKILL.md, provide input/output paths and allow Python execution. For a CLI-only integration, pass the argument list directly to a subprocess and handle a nonzero exit as failure. Review each plan and file path before execution.

## 2. Check the runtime

Run these commands in the folder containing SKILL.md, using the same interpreter as the agent.

```sh
python scripts/pdf_edit.py setup
python scripts/pdf_edit.py doctor
```

A successful check prints the Python version and engine `1.27.2.3`. Setup reuses the pinned dependency if present. Otherwise pip installs a binary wheel into a versioned directory under `~/.cache/pdf-edit/`. Editing commands work offline after setup.

**Offline preparation.** On a connected machine matching the target OS, architecture and Python version, run `python -m pip download --only-binary=:all: -r requirements.txt -d wheels`. Transfer the wheels and skill together. In the offline Python environment run `python -m pip install --no-index --find-links wheels -r requirements.txt`, then `doctor`. A supported prebuilt wheel must exist.

**Optional download check.** Compare the SHA-256 hash with the release checksum before extraction. Use `Get-FileHash .\pdf-edit.zip -Algorithm SHA256` in PowerShell, `shasum -a 256 pdf-edit.zip` on macOS or `sha256sum pdf-edit.zip` on Linux.

## 3. Ask the agent

Attach the sample or provide a path the agent can access. In Codex start with `$pdf-edit`. In Claude Code start with `/pdf-edit`.

> In sample.pdf, change 2026-06-15 to 2026-06-18 and 松林会议室 to 竹影会议室. Add 已更新 in green at the bottom right. Save as updated.pdf and compare the original and final page.

Check the date, room, unchanged time and table rules against the [expected preview](after.png). Use a new output path if you repeat the test.

## 4. Run the same task yourself

```sh
python scripts/pdf_edit.py inspect examples/sample.pdf --pages 1 --lines
python scripts/pdf_edit.py apply examples/sample.pdf examples/changes.json --dry-run
python scripts/pdf_edit.py apply examples/sample.pdf examples/changes.json -o updated.pdf
python scripts/pdf_edit.py inspect updated.pdf --pages 1 --lines
python scripts/pdf_edit.py render updated.pdf --pages 1 -o preview
```

The dry run should report one match per replacement. Open `preview/page-0001.png` and check the visible result. For your own file, copy [changes.json](../examples/changes.json), change the fields and run the same steps with your filenames. CLI paths start from the working directory. Each file referenced in JSON is resolved relative to the plan. Never run a plan you have not reviewed.

### Split, merge and rotate

To extract the third and first pages, save the following as `pages.json` next to `appendix.pdf`. It uses a main file with at least three pages. The second step rotates the **new** first page. The last step copies page 1 of the appendix.

```json
[
  {"op":"select","pages":[3,1]},
  {"op":"rotate","pages":1,"degrees":90},
  {"op":"append","file":"appendix.pdf","pages":1}
]
```

Run `python scripts/pdf_edit.py apply main.pdf pages.json -o combined.pdf`. For multiple split files, run separate select plans against the same original, using a unique output name for each. Inspect links, bookmarks, page order and orientation afterward.

## 5. Troubleshoot and update

| Symptom | What to check |
| --- | --- |
| Skill missing | Check for nested `pdf-edit/pdf-edit/`, a version suffix or a missing SKILL.md. Reopen in a trusted workspace. Confirm the host allows custom skills. |
| Dependency error | Use the agent's interpreter for setup and doctor. Check pip, wheel support and network policy. An offline host needs a prepared environment. |
| Zero or multiple matches | Inspect the exact case, spaces, page and count. Do not relax the match count unless every hit is intended. Scanned pixels cannot be replaced as text. |
| Text too wide or missing glyphs | Shorten the replacement or supply a suitable TTF/OTF font. Verify the result before specifying a smaller size. |
| Output exists | Pick a fresh output filename or preview directory. The installer also refuses to overwrite an existing skill. |
| A protected file is rejected | Use an authorized, unsigned, noninteractive source copy. Avoid this workflow for form filling, secure redaction or signature preservation. |

To upgrade, move the installed folder outside the skills search path, install the new version and run the sample. Restore the old copy if needed. To uninstall, remove only the installed `pdf-edit/` directory or disable the uploaded skill in the host. The dependency cache can be shared by other installations.
