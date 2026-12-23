# PDF Edit · PDF 编辑技能

[English](README.md) · 简体中文 · **[下载可导入的 pdf-edit.zip](https://github.com/xianxian5218/pdf-edit/releases/latest/download/pdf-edit.zip)** · [安装与使用教程](docs/guide.zh-CN.md) · [所有版本](https://github.com/xianxian5218/pdf-edit/releases)

用一句话修改已有 PDF。智能体会在自己的运行环境里调用 Python 脚本，检查修改范围，再另存一份新文件。支持中英文，也可以脱离智能体直接使用命令行。

> 把工作坊日期改为 2026 年 6 月 18 日，将“松林会议室”改为“竹影会议室”，右下角用绿色标注“已更新”。保留时间和表格线，另存副本。

| [原始 PDF](examples/sample.pdf) | 按[示例清单](examples/changes.json)修改后的页面 |
| :---: | :---: |
| ![6 月 15 日，松林会议室](docs/before.png) | ![6 月 18 日，竹影会议室，右下角标注已更新](docs/after.png) |

## 选一种方式安装

在发布页的 **Assets** 里选择 **pdf-edit.zip**。压缩包内只有一层 `pdf-edit/`。GitHub 自动生成的 Source code 压缩包会给目录加上版本后缀。若下载了源码包，进入解压后的目录运行安装器，或在手动复制前把文件夹改名为 `pdf-edit`。

| 使用环境 | 安装方式 | 如何调用 |
| --- | --- | --- |
| [Claude 网页版](https://support.claude.com/en/articles/12512180-use-skills-in-claude) | 在 **Plugins → Add → Upload plugin** 上传原 ZIP，启用技能和代码执行 | 附上 PDF，输入“请用 pdf-edit ……” |
| [Codex](https://developers.openai.com/codex/skills/) | 解压后进入技能目录，运行 `python install.py codex --user --with-deps` | 输入 `$pdf-edit` 和具体要求 |
| [Claude Code](https://code.claude.com/docs/en/skills) | 解压后进入技能目录，运行 `python install.py claude --user --with-deps` | 输入 `/pdf-edit` 和具体要求 |
| 其他兼容 [Agent Skills](https://agentskills.io/specification) 的框架 | 将整个目录放入宿主的技能搜索路径，允许智能体运行 Python | 指定使用 `pdf-edit` |

需要 **Python 3.10+**、pip 和指定版本的 PyMuPDF。Windows 可把 `python` 换成 `py -3`，macOS 或 Linux 可换成 `python3`。首次安装可能需要联网下载依赖。宿主还需要允许代码执行。详见[手动导入、离线安装与故障排查](docs/guide.zh-CN.md)。

## 不用智能体也能试

进入解压后的技能目录，依次运行以下命令。再次运行时请换一个未使用的输出文件名和预览目录。

```sh
python scripts/pdf_edit.py setup
python scripts/pdf_edit.py apply examples/sample.pdf examples/changes.json --dry-run
python scripts/pdf_edit.py apply examples/sample.pdf examples/changes.json -o updated.pdf
python scripts/pdf_edit.py render updated.pdf -o preview
```

打开 `preview/page-0001.png`，与上方右图核对。原文件仍显示 6 月 15 日。带有 `--dry-run` 的命令会在内存中完成预演，报告匹配的页码和位置。

## 可以这样提要求

| 任务 | 示例 |
| --- | --- |
| 替换、删除、高亮可选文字 | “只把第 2 页的 2026-06-15 改为 2026-06-18。如果匹配多处，先停下来。” |
| 插图、加字或水印 | “在每页底部空白处加浅灰色‘草稿’水印，避开页码。” |
| 提取、重排、旋转、删除页面 | “依次保留第 4、1、2 页，再把新的第 1 页顺时针旋转 90 度。” |
| 合并文档 | “在主文件后追加附件的前两页，核对合并后的总页数。” |

参考[实操教程](docs/guide.zh-CN.md)和[中文参数表](references/operations.zh-CN.md)。所有输出均拒绝覆盖已有文件。清单按顺序执行，下一步看到的是上一步处理后的页码。

## 适用范围和隐私

- 原位换字适合横排、可选中、属于同一字体片段的短文本。替代字体可能改变外观和复制文字时的顺序。暂不提供扫描件 OCR 或段落重排。请核对修改后页面，特别留意扫描底图和水印。
- 普通删字不能保证彻底脱敏。检测到加密、修改权限受限、交互表单、签名标志或待应用的涂销标记时，脚本会拒绝编辑。重排页面后应复核书签和链接。
- 编辑命令不会上传 PDF。云端智能体仍可能接收附件和工具输出。请先检查外部修改清单中的文件路径，避免把敏感原件放进公开的 Issue。

## 参与开发

准备好依赖后，运行 `python -B tests/test_cli.py -v` 执行测试。在源码目录运行 `python -B build.py` 可在 `dist/` 生成导入包和 SHA-256 校验文件。反馈问题时，请附上不含真实个人信息的最小复现样例和清单。

项目采用 [AGPL-3.0-only](LICENSE) 开源。运行依赖单独安装，详见 [PyMuPDF 许可说明](https://pypi.org/project/PyMuPDF/1.27.2.3/#licensing)。
