"""Copy this skill to an agent's skill directory. Python 3.10+."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

FILES = (
    "SKILL.md", "agents/openai.yaml", "scripts/pdf_edit.py",
    "references/operations.md", "references/operations.zh-CN.md",
    "LICENSE", "README.md", "README.zh-CN.md", "requirements.txt",
    "docs/guide.md", "docs/guide.zh-CN.md", "docs/before.png", "docs/after.png",
    "examples/changes.json", "examples/sample.pdf", "tests/test_cli.py",
    "install.py", "build.py",
)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("agent", choices=["codex", "claude", "custom"])
    target = cli.add_mutually_exclusive_group()
    target.add_argument("--user", action="store_true", help="install for your user instead of this project")
    target.add_argument("--skills-dir", type=Path, help="parent of pdf-edit/ for a custom harness")
    cli.add_argument("--with-deps", action="store_true", help="prepare PDF runtime in the user cache")
    args = cli.parse_args()
    if (args.agent == "custom") != (args.skills_dir is not None):
        cli.error("use --skills-dir only and always with custom")
    base = Path.home() if args.user else Path.cwd()
    root = args.skills_dir or base / (".agents" if args.agent == "codex" else ".claude") / "skills"
    dest = root.expanduser().resolve() / "pdf-edit"
    src = Path(__file__).resolve().parent
    if dest.exists() or dest.is_symlink() or src in dest.parents:
        cli.error(f"Choose a new destination outside the source. No overwrite: {dest}")
    if args.with_deps:
        subprocess.run([sys.executable, str(src/"scripts/pdf_edit.py"), "setup"], check=True)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)/dest.name
        stage.mkdir()
        for item in FILES:
            (stage/item).parent.mkdir(exist_ok=True)
            shutil.copyfile(src/item, stage/item)
        stage.rename(dest)
    print(f"Installed: {dest}")


if __name__ == "__main__":
    main()
