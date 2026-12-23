# PDF Edit 安装与使用教程

[中文首页](../README.zh-CN.md) · [English](guide.md) · [中文参数表](../references/operations.zh-CN.md)

## 1. 选择安装位置

### Claude 网页版

1. 在 GitHub 发布页的 Assets 中下载 `pdf-edit.zip`，保持压缩状态。
2. 打开 [Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude)，进入 **Plugins → Add → Upload plugin**。如果侧栏显示 Customize，依次选择 **Customize → Skills → + → Create skill → Upload a skill**。
3. 上传 ZIP，启用 PDF Edit，检查工作区是否允许代码执行和依赖安装。企业或团队账号可能受管理员设置限制。
4. 新建对话，把[示例 PDF](../examples/sample.pdf)作为附件上传，试用第 3 节的提示词。电脑上安装的 Python 不会自动同步到云端运行环境。

### Codex 和 Claude Code

解压 ZIP，进入同时包含 `SKILL.md` 和 `install.py` 的文件夹。在该目录打开终端，执行 `python --version` 确认版本为 3.10 或更高。若系统使用 `py -3` 或 `python3`，请把以下命令中的 `python` 统一替换。根据使用的工具执行其中一行。

```sh
python install.py codex --user --with-deps
python install.py claude --user --with-deps
```

出现 `Installed` 和路径后，重新打开项目会话。也可以手动复制完整文件夹，保留 `scripts/`、`references/` 等子目录。复制后路径末尾应为 `pdf-edit/SKILL.md`。

| 安装范围 | [Codex](https://developers.openai.com/codex/skills/) | [Claude Code](https://code.claude.com/docs/en/skills) |
| --- | --- | --- |
| 当前用户的所有项目 | `~/.agents/skills/pdf-edit/` | `~/.claude/skills/pdf-edit/` |
| 仅当前项目 | `.agents/skills/pdf-edit/` | `.claude/skills/pdf-edit/` |

Windows 的 `~` 通常对应 `%USERPROFILE%`。如果只想安装到某个项目，请在**目标项目根目录**执行安装器，省略 `--user` 并填入安装脚本的实际路径。比如项目与解压目录同级时，可执行 `python ../pdf-edit/install.py codex --with-deps`。

### 其他智能体框架

确认框架实际扫描的技能目录。例如运行 `python install.py custom --skills-dir "./my-harness/skills" --with-deps`，安装器会自动加上最后一级 `pdf-edit`。宿主需要能读取 SKILL.md、运行 Python，并提供输入和输出路径。仅支持命令行调用的框架可以直接向子进程传入参数列表，读取 JSON 结果，并将非零退出码视为失败。执行前检查清单和每个文件路径。

## 2. 检查运行环境

进入包含 SKILL.md 的文件夹，使用与智能体一致的 Python 解释器。

```sh
python scripts/pdf_edit.py setup
python scripts/pdf_edit.py doctor
```

成功时会输出 Python 版本和引擎版本 `1.27.2.3`。如果当前环境缺少该版本，setup 会通过 pip 下载预编译依赖到 `~/.cache/pdf-edit/` 下的独立目录。准备好依赖后，编辑命令可离线运行。

**离线安装**时，在联网且系统、架构和 Python 版本与目标设备一致的电脑上运行 `python -m pip download --only-binary=:all: -r requirements.txt -d wheels`。将 wheels 目录和技能包一同复制到离线设备，在目标 Python 环境运行 `python -m pip install --no-index --find-links wheels -r requirements.txt`，最后执行 doctor。需要有适配目标平台的预编译包。

**如需核对下载文件**，将 ZIP 的 SHA-256 与发布页附带的校验值对比。PowerShell 使用 `Get-FileHash .\pdf-edit.zip -Algorithm SHA256`，macOS 使用 `shasum -a 256 pdf-edit.zip`，Linux 使用 `sha256sum pdf-edit.zip`。

## 3. 用一句话试用

把示例 PDF 发给智能体，或提供它能读取的路径。Codex 可用 `$pdf-edit` 开头，Claude Code 可用 `/pdf-edit` 开头。

> 请用 pdf-edit 将 sample.pdf 中的 2026-06-15 改为 2026-06-18，把松林会议室改为竹影会议室，右下角加绿色“已更新”。另存为 updated.pdf，核对修改前后的页面。

打开[预期结果](after.png)，核对日期、地点、未修改的时间和表格线。重复测试请换一个新文件名。

## 4. 用命令行完成相同操作

```sh
python scripts/pdf_edit.py inspect examples/sample.pdf --pages 1 --lines
python scripts/pdf_edit.py apply examples/sample.pdf examples/changes.json --dry-run
python scripts/pdf_edit.py apply examples/sample.pdf examples/changes.json -o updated.pdf
python scripts/pdf_edit.py inspect updated.pdf --pages 1 --lines
python scripts/pdf_edit.py render updated.pdf --pages 1 -o preview
```

第二条命令应显示两次替换各命中 1 处。打开 `preview/page-0001.png` 检查画面。处理自己的文件时，先复制[修改清单](../examples/changes.json)，再根据提取的文字与坐标修改参数，重复这些步骤。命令行路径从当前工作目录计算，清单内的文件路径从清单所在目录计算。

### 拆分、旋转和合并

假设 `main.pdf` 至少有三页。在 `appendix.pdf` 所在目录创建 `pages.json`，保存以下内容。第一步依次提取第 3、1 页，第二步旋转**新的**第 1 页，最后追加附件的第 1 页。

```json
[
  {"op":"select","pages":[3,1]},
  {"op":"rotate","pages":1,"degrees":90},
  {"op":"append","file":"appendix.pdf","pages":1}
]
```

在这些文件和脚本都可访问的目录中运行 `python scripts/pdf_edit.py apply main.pdf pages.json -o combined.pdf`。要拆成多个文件，请针对同一份原件分别执行不同的 select 清单，每次使用新输出路径。完成后检查页面顺序、方向、书签和链接。

## 5. 常见问题与升级

| 现象 | 排查方式 |
| --- | --- |
| 列表里找不到技能 | 检查是否多套了一层目录、文件夹名带版本号，或漏了 SKILL.md。重新打开受信任项目，确认宿主允许自定义技能。 |
| 依赖报错 | 用智能体实际使用的解释器执行 setup 和 doctor。检查 pip、预编译包兼容性与网络权限。离线宿主需预装依赖。 |
| 匹配为零或匹配过多 | 检查实际提取的大小写、空格和页码，确认每个命中都是目标后再调整匹配次数。图片里的文字不能直接替换。 |
| 文字放不下或缺字 | 缩短内容，或指定覆盖这些字形的 TTF/OTF 字体。手动缩小字号前先查看页面。 |
| 输出已存在 | 换用新的文件名或预览目录。安装器也会拒绝覆盖已有技能。 |
| 文件受保护 | 使用有权修改的未签名、非交互式源文件。填写交互表单、彻底脱敏和维护数字签名需要专用工具。 |

升级时先把旧版移出搜索目录，再安装新版并跑一遍示例。如有问题可恢复原副本。卸载时仅移除安装好的 `pdf-edit/`，或在云端关闭技能。其他安装可能仍共用依赖缓存。
