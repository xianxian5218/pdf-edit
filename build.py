"""Build a reproducible Agent Skills archive without including local user files."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from install import FILES

ROOT = Path(__file__).resolve().parent


def build():
    dest = ROOT / "dist"
    dest.mkdir(exist_ok=True)
    archive = dest / "pdf-edit.zip"
    assert len(FILES) == len(set(FILES))
    with ZipFile(archive, "w") as z:
        for name in sorted(FILES):
            file = ROOT / name
            if file.is_symlink() or not file.resolve().is_relative_to(ROOT):
                raise ValueError(f"Unsafe input: {name}")
            content = file.read_bytes()
            if file.suffix not in (".png", ".pdf"):
                content = content.replace(b"\r\n", b"\n")
            item = ZipInfo("pdf-edit/" + name)
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            z.writestr(item, content, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(archive) as z:
        if z.testzip() or "pdf-edit/SKILL.md" not in z.namelist():
            raise RuntimeError("Invalid skill archive")
    checksum = f"{sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n"
    (dest / "pdf-edit.zip.sha256").write_text(checksum, encoding="ascii", newline="\n")
    print(checksum.strip())


if __name__ == "__main__":
    build()
