# /// script
# requires-python = ">=3.10"
# dependencies = ["PyMuPDF==1.27.2.3"]
# ///
"""Local PDF editing with one-based page numbers. Paths in a plan are relative to that plan."""
from __future__ import annotations

import argparse
from collections import Counter
from importlib.metadata import version, PackageNotFoundError
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ENGINE = "1.27.2.3"
CACHE = Path.home()/".cache"/"pdf-edit"/f"{ENGINE}-{sys.implementation.cache_tag}-{sys.platform}"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def ready():
    try:
        return version("PyMuPDF") == ENGINE
    except PackageNotFoundError:
        return False


def load_engine(setup):
    global pdf
    if not ready() and not CACHE.is_dir() and setup:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=CACHE.parent) as tmp:
            stage = Path(tmp)/"packages"
            subprocess.run([sys.executable, "-m", "pip", "install", "--only-binary=:all:",
                            "--disable-pip-version-check", "--target", str(stage),
                            f"PyMuPDF=={ENGINE}"], stdout=sys.stderr, check=True)
            stage.rename(CACHE)
    if not ready() and CACHE.is_dir():
        sys.path.insert(0, str(CACHE))
    require(ready(), f"Need PyMuPDF=={ENGINE}. Run this script with setup or use uv run --script.")
    import pymupdf as pdf
    pdf.TOOLS.mupdf_display_errors(False)
    pdf.TOOLS.mupdf_display_warnings(False)
    pdf.TOOLS.set_small_glyph_heights(True)


def number(value, low=0, high=100000):
    require(type(value) in (float, int) and low <= value <= high, f"Expected number in [{low}, {high}]")
    return float(value)


def string(s):
    require(type(s) is str and s.strip() and s.isprintable(), "Expected printable nonempty single line")
    return s


def pages(value, total):
    if value == "all":
        return list(range(1, total+1))
    values = value if isinstance(value, list) else [value]
    require(values and all(type(i) is int and 1 <= i <= total for i in values)
            and len(set(values)) == len(values), f"Use distinct page numbers from 1 to {total}")
    return values


def dimensions(page):
    return pdf.Rect(0, 0, page.cropbox.width, page.cropbox.height)


def open_pdf(path, edit=False):
    require(Path(path).is_file(), f"Missing input: {path}")
    doc = pdf.open(str(path))
    require(doc.is_pdf and not doc.needs_pass and doc.page_count, "Need a readable, unlocked PDF")
    if edit:
        require(not doc.is_repaired, "Input required repair. Check it separately first.")
        require(doc.permissions & pdf.PDF_PERM_MODIFY and not doc.metadata.get("encryption"),
                "Editing restricted or encrypted PDF is unsupported")
        require(not doc.is_form_pdf and doc.get_sigflags() <= 0,
                "Interactive forms or signatures detected. Use a dedicated workflow.")
        require(all(a.type[0] != pdf.PDF_ANNOT_REDACT for p in doc for a in p.annots()),
                "Resolve pending redactions before editing")
    return doc


def lines(page):
    raw = page.get_text("rawdict", flags=pdf.TEXTFLAGS_RAWDICT & ~pdf.TEXT_PRESERVE_IMAGES)
    for block in raw["blocks"]:
        for line in block.get("lines", []):
            chars = [(c, s) for s in line["spans"] for c in s["chars"]]
            if chars:
                yield line, chars, "".join(c["c"] for c, _ in chars)


def inspect(doc, indices, detail):
    data = []
    for i in indices:
        p = doc[i-1]
        rows = list(lines(p))
        rec = dict(page=i, size=list(dimensions(p))[2:], rotation=p.rotation,
                   text_lines=len(rows), images=len(p.get_image_info()))
        if detail:
            rec["lines"] = [dict(text=t, box=l["bbox"], origin=cs[0][0]["origin"],
                                 size=cs[0][1]["size"], font=cs[0][1]["font"]) for l, cs, t in rows]
        data.append(rec)
    return dict(count=len(doc), forms=bool(doc.is_form_pdf), pages=data)


def color(value):
    require(isinstance(value, str) and re.fullmatch("#[0-9a-fA-F]{6}", value), "Use #RRGGBB")
    return tuple(n/255 for n in bytes.fromhex(value[1:]))


def signature(c):
    return (c["c"], *(round(v, 1) for v in c["origin"]))


def inventory(page):
    return Counter(signature(c) for _, cs, _ in lines(page) for c, _ in cs if not c["c"].isspace())


def font_for(text, op, folder, flags=0):
    if "font" in op:
        path = folder/string(op["font"])
        require(path.is_file() and path.suffix.lower() in (".ttf", ".otf"), "Need a TTF/OTF font file")
        font = pdf.Font(fontfile=str(path))
    elif text.isascii():
        font = pdf.Font(("cobo" if flags & 16 else "cour") if flags & 8 else
                        ("hebo" if flags & 16 else "helv"))
    else:
        font = pdf.Font("china-s")
    require(all(font.has_glyph(ord(ch)) for ch in text), "Missing glyph. Supply a font covering the text.")
    return font


def layout(page, text, op, folder, start=None, width=None, span=None):
    string(text)
    span = span or {}
    font = font_for(text, op, folder, span.get("flags", 0))
    size = number(op.get("size", span.get("size", 12)), 1, 500)
    unit = font.text_length(text, fontsize=1)
    require(unit > 0, "Text has zero width")
    if width is not None:
        fit = width/unit
        require(fit >= (size * 0.75 if "size" not in op else size - 0.01),
                "Replacement too wide. Use shorter text, a narrower font or an explicit smaller size.")
        size = min(size, fit)
    if start is None:
        start = (number(op["x"]), number(op["y"]))
    x, y = start
    box = pdf.Rect(x, y-size*font.ascender, x+unit*size, y-size*font.descender)
    require(dimensions(page).contains(box), "Text extends outside the page")
    ink = color(op.get("color", f"#{span.get('color', 0):06x}"))
    return (font, size, (x, y), text, ink, number(op.get("opacity", 1), 0.01, 1))


def draw(page, spec):
    font, size, origin, text, ink, opacity = spec
    before = inventory(page)
    writer = pdf.TextWriter(dimensions(page))
    writer.append(origin, text, font=font, fontsize=size)
    writer.write_text(page, color=ink, opacity=opacity)
    added = inventory(page) - before
    require(Counter(ch for ch, _, _ in added.elements()) == Counter(ch for ch in text if not ch.isspace()),
            "Written glyphs could not be verified. Check font coverage or page geometry.")
    require(all(abs(y-origin[1]) < 0.3 for _, _, y in added),
            "Text baseline shifted. Check crop box and rotation.")


def matches(doc, indices, op):
    old = string(op["find"])
    count = op.get("expected", 1)
    require(type(count) is int and count > 0, "expected must be a positive integer")
    found = []
    for i in indices:
        for line, chars, text in lines(doc[i-1]):
            for m in re.finditer(re.escape(old), text):
                require(tuple(line["dir"]) == (1, 0) and line["wmode"] == 0, "Need horizontal text")
                hit = chars[m.start():m.end()]
                box = pdf.Rect(hit[0][0]["bbox"])
                for c, _ in hit[1:]:
                    box |= pdf.Rect(c["bbox"])
                found.append((i, hit, box))
    require(len(found) == count, f"Expected {count} matches, found {len(found)}. Inspect page lines.")
    return found


def edit_matches(doc, indices, op, folder):
    hits = matches(doc, indices, op)
    for i in sorted({i for i, _, _ in hits}):
        page = doc[i-1]
        expected = inventory(page)
        writes = []
        for n, hit, box in hits:
            if n != i:
                continue
            if op["op"] == "highlight":
                a = page.add_highlight_annot(box)
                a.set_colors(stroke=color(op.get("color", "#FFDE45")))
                a.update()
                continue
            if op["op"] == "replace":
                first, span = hit[0]
                require(all(s is span for _, s in hit), "Replacement crosses font spans. Select a shorter phrase.")
                writes.append(layout(page, op["text"], op, folder, first["origin"],
                                     box.x1-first["origin"][0], span))
            # Inset the deletion area so adjacent lines and glyphs are less likely to be hit.
            dx, dy = min(0.4, box.width/5), box.height*0.30
            area = box + (dx, dy, -dx, -dy)
            require(not any(area.intersects(pdf.Rect(link["from"])) for link in page.get_links()),
                    "Edit touches a hyperlink. Review the link separately.")
            page.add_redact_annot(area, fill=False, cross_out=False)
            expected.subtract(signature(c) for c, _ in hit if not c["c"].isspace())
        if op["op"] != "highlight":
            require(page.apply_redactions(images=0, graphics=0), "Could not remove original text")
            require(inventory(page) == expected, "Removal changed neighboring text or left original glyphs")
            for spec in writes:
                draw(page, spec)
    return dict(matches=len(hits), locations=[dict(page=i, box=list(box)) for i, _, box in hits])


FIELDS = {
    "replace": ("find text", "expected font color size"),
    "erase": ("find", "expected"),
    "highlight": ("find", "expected color"),
    "text": ("text x y", "size font color opacity"),
    "image": ("file rect", ""),
    "rotate": ("degrees", ""),
    "select": ("pages", ""),
    "delete": ("pages", ""),
    "append": ("file", ""),
}


def operate(doc, op, folder):
    require(isinstance(op, dict) and op.get("op") in FIELDS, "Unknown op. See references/operations.md")
    kind = op["op"]
    required, optional = FIELDS[kind]
    missing = set(required.split()) - op.keys()
    extra = op.keys() - set((required+" "+optional+" op pages").split())
    require(not missing and not extra, f"Missing {sorted(missing)}, unknown {sorted(extra)}")
    indices = [] if kind == "append" else pages(op.get("pages", "all"), len(doc))
    if kind in ("replace", "erase", "highlight"):
        return edit_matches(doc, indices, op, folder)
    if kind == "select":
        doc.select([i-1 for i in indices])
    elif kind == "delete":
        require(len(indices) < len(doc), "Cannot delete all pages")
        doc.delete_pages([i-1 for i in indices])
    elif kind == "append":
        with open_pdf(folder/string(op["file"]), edit=True) as other:
            for n in pages(op.get("pages", "all"), len(other)):
                doc.insert_pdf(other, from_page=n-1, to_page=n-1)
    else:
        require("pages" in op, "Specify pages or explicitly use all")
        for i in indices:
            page = doc[i-1]
            if kind == "text":
                draw(page, layout(page, op["text"], op, folder))
            elif kind == "rotate":
                deg = op["degrees"]
                require(type(deg) is int and deg in (90, 180, 270, -90), "Use 90, -90, 180 or 270")
                page.set_rotation((page.rotation+deg) % 360)
            elif kind == "image":
                img = folder/string(op["file"])
                require(img.is_file() and img.suffix.lower() in (".png", ".jpeg", ".jpg"), "Need PNG/JPEG")
                require(type(op["rect"]) is list and len(op["rect"]) == 4, "rect needs four numbers")
                area = pdf.Rect([number(v) for v in op["rect"]])
                require(not area.is_empty and dimensions(page).contains(area), "Invalid or off-page rect")
                page.insert_image(area, filename=str(img), keep_proportion=True)
    return dict(page_count=len(doc))


def unique_object(pairs):
    require(len(dict(pairs)) == len(pairs), "Duplicate JSON key")
    return dict(pairs)


def check_output(path, suffix):
    require(path.suffix.lower() == suffix, f"Output must end in {suffix}")
    require(not path.exists() and not path.is_symlink(), f"Output already exists: {path}")


def publish(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    f = path.open("xb")
    try:
        with f:
            f.write(data)
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def apply(doc, args):
    if args.output:
        check_output(args.output, ".pdf")
    plan = json.loads(args.plan.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
    require(type(plan) is list and plan, "Plan must be a nonempty JSON array")
    report = []
    for n, op in enumerate(plan, 1):
        try:
            result = operate(doc, op, args.plan.resolve().parent)
            report.append({"step": n, "op": op["op"], **result})
        except Exception as exc:
            raise ValueError(f"Step {n}: {exc}") from exc
    data = doc.tobytes(garbage=4, deflate=True)
    with pdf.open(stream=data, filetype="pdf") as saved:
        require(not saved.is_repaired and len(saved) == len(doc), "Output validation failed")
        for a, b in zip(doc, saved):
            require(a.rect == b.rect and a.rotation == b.rotation and inventory(a) == inventory(b),
                    f"Reopen check failed on page {a.number+1}")
    if args.output:
        publish(args.output, data)
    return dict(dry_run=args.dry_run, output=str(args.output) if args.output else None,
                pages=len(doc), steps=report)


def run():
    cli = argparse.ArgumentParser(description=__doc__)
    subs = cli.add_subparsers(dest="cmd", required=True)
    subs.add_parser("setup", help="install the pinned PDF engine in a private user cache if absent")
    subs.add_parser("doctor", help="check the runtime without installing anything")
    for name in ("inspect", "render", "apply"):
        p = subs.add_parser(name)
        p.add_argument("input", type=Path)
        if name == "apply":
            p.add_argument("plan", type=Path)
            group = p.add_mutually_exclusive_group(required=True)
            group.add_argument("-o", "--output", type=Path)
            group.add_argument("--dry-run", action="store_true")
        else:
            p.add_argument("--pages", nargs="+", type=int)
            if name == "inspect":
                p.add_argument("--lines", action="store_true")
            else:
                p.add_argument("-o", "--output", required=True, type=Path, help="PNG directory")
                p.add_argument("--dpi", type=int, default=144)
    args = cli.parse_args()
    load_engine(args.cmd == "setup")
    if args.cmd in ("setup", "doctor"):
        return dict(engine=pdf.VersionBind, python=sys.version.split()[0])
    with open_pdf(args.input, args.cmd == "apply") as doc:
        if args.cmd == "apply":
            return apply(doc, args)
        indices = pages(args.pages or "all", len(doc))
        if args.cmd == "inspect":
            return inspect(doc, indices, args.lines)
        number(args.dpi, 36, 400)
        paths = [args.output / f"page-{i:04}.png" for i in indices]
        for path in paths:
            check_output(path, ".png")
        for i, path in zip(indices, paths):
            page = doc[i-1]
            require(page.rect.get_area()*(args.dpi/72)**2 <= 40000000, "Reduce DPI")
            publish(path, page.get_pixmap(dpi=args.dpi).tobytes("png"))
        return dict(images=list(map(str, paths)))


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    try:
        print(json.dumps(run(), ensure_ascii=False))
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
