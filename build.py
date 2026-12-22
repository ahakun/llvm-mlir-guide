#!/usr/bin/env python3
"""Builds index.html from src/*.html. Every code block is read from a file, never typed into the page."""
import html
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
REPO = ROOT.parent / "nnsimple-exercises"
EDITED = {  # section 3.1 of the guide changes one line in each of these files
    "nnsimple-opt/nnsimple-opt.cpp": "\n  registerAllDialects(registry);",
    "lib/NNSimple/NNSimplePasses.cpp": "if (!reluOp.getOperand().hasOneUse())",
}
PARTS = ["intro.html", "part0.html", "part1.html", "part2.html", "part3.html", "part4.html", "part5.html"]
LANG = {".c": "c", ".cpp": "cpp", ".h": "cpp", ".inc": "cpp", ".ll": "llvm", ".mlir": "mlir", ".td": "tablegen", ".s": "asm"}
BADGE = {"ran": "ran here", "example": "example file", "repo": "nnsimple repo"}
PLACEHOLDER = re.compile(r"\{\{(\w+):([^|}]+)((?:\|[^|}]+)*)\}\}")
log = []


def fail(message):
    sys.exit(f"build.py: {message}")


def read(path):
    if not path.exists():
        fail(f"missing {path} (run run_examples.py first)")
    return path.read_text().rstrip("\n").split("\n")


def options(raw):
    opts = {}
    for item in filter(None, raw.split("|")):
        key, _, value = item.partition("=")
        opts[key.strip()] = value.strip()
    return opts


def annotate(lines, opts, what):
    notes = {int(k[4:]) - 1: v for k, v in opts.items() if k.startswith("note")}
    width = max((len(lines[i]) for i in notes), default=0)
    for i, text in notes.items():
        if not lines[i].strip() or ";" in lines[i]:
            fail(f"{what}: note{i + 1} is on a blank or already commented line")
        lines[i] = f"{lines[i]:<{width}}  ; {text}"
    return bool(notes)


def select(lines, opts, what):
    start = 1
    if "fn" in opts:
        first = next((i for i, l in enumerate(lines) if re.match(rf"define .*@{opts['fn']}\(", l)), None)
        if first is None:
            fail(f"{what}: no function {opts['fn']}")
        last = next(i for i in range(first, len(lines)) if lines[i] == "}")
        start, lines = first + 1, lines[first:last + 1]
    if "lines" in opts:
        # "6,36-86" picks several ranges; a "..." line marks each gap.
        picked, start, last = [], None, None
        for part in opts["lines"].split(","):
            a, _, b = part.partition("-")
            a, b = int(a), int(b or a)
            if b > len(lines):
                fail(f"{what}: asked for lines {a}-{b}, file has {len(lines)}")
            if last is not None and a > last + 1:
                skipped = lines[last]
                picked.append(skipped[:len(skipped) - len(skipped.lstrip())] + "...")
            picked += lines[a - 1:b]
            start, last = start or a, b
        lines = picked
    if "nodir" in opts:
        lines = [l for l in lines if not re.match(r"\s*\.|\s+#", l)]
    if "expect" in opts and opts["expect"] not in lines[0]:
        fail(f"{what}: first line is {lines[0]!r}, expected it to contain {opts['expect']!r}")
    log.append(f"{what}: {len(lines)} lines from {start}: {lines[0].strip()[:50]!r} .. {lines[-1].strip()[:30]!r}")
    return lines


def figure(kind, caption, lines, lang, noted=False):
    code = html.escape("\n".join(lines), quote=False)
    extra = "<span>comments at line ends added by the guide</span>" if noted else ""
    return (f'<figure class="code {kind}"><figcaption><span class="badge">{BADGE[kind]}</span>'
            f'<span class="where">{html.escape(caption)}</span>{extra}</figcaption>'
            f'<pre><code data-lang="{lang}">{code}</code></pre></figure>')


def expand(match):
    kind, arg, opts = match.group(1), match.group(2), options(match.group(3))
    what = f"{kind}:{arg}"
    if kind == "cmd":
        rows = "\n".join(f'<span class="prompt">$ </span><span class="line">{html.escape(l, quote=False)}</span>'
                         for l in read(ROOT / "out" / f"{arg}.cmd.txt"))
        return f'<div class="cmd"><button class="copy" type="button">Copy</button><pre>{rows}</pre></div>'
    if kind == "inline":
        return html.escape(" ".join(read(ROOT / "out" / f"{arg}.out.txt")).strip())
    if kind == "out":
        lines = select(read(ROOT / "out" / f"{arg}.out.txt"), opts, what)
        return figure("ran", opts.get("cap", "output"), lines, opts.get("lang", "text"), annotate(lines, opts, what))
    if kind == "file":
        path = ROOT / arg
        lines = select(read(path), opts, what)
        caption = opts.get("cap", arg)
        if "lines" in opts:
            caption += f", lines {opts['lines'].replace(',', ' and ')}"
        return figure("ran" if arg.startswith("out/") else "example", caption, lines,
                      opts.get("lang", LANG.get(path.suffix, "text")), annotate(lines, opts, what))
    if kind in ("repo", "git"):
        ref = None
        if kind == "git":
            ref, _, arg = arg.partition(":")
        path, _, span = arg.rpartition(":")
        if "expect" not in opts:
            fail(f"{what}: repo snippets need expect=")
        if ref:
            text = subprocess.run(["git", "-C", str(REPO), "show", f"{ref}:{path}"],
                                  check=True, capture_output=True, text=True).stdout
            lines = text.rstrip("\n").split("\n")
        else:
            lines = read(REPO / path)
        opts["lines"] = span
        lines = select(lines, opts, what)
        caption = f"{path}, lines {span}" + (f" (branch {ref.removeprefix('origin/')})" if ref else "")
        return figure("repo", caption, lines, opts.get("lang", LANG.get(pathlib.Path(path).suffix, "cmake")))
    fail(f"unknown placeholder {match.group(0)}")


def main():
    dirty = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--untracked-files=no"],
                           check=True, capture_output=True, text=True).stdout.splitlines()
    dirty = [line for line in dirty if line[3:] not in EDITED]
    if dirty:
        fail(f"{REPO} has local changes; repo snippets would not match the commit")
    for path, changed in EDITED.items():
        if changed not in (REPO / path).read_text():
            fail(f"{path} does not have the change of section 3.1 (run run_examples.py first)")
    commit = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"],
                            check=True, capture_output=True, text=True).stdout.strip()
    body = "\n".join((ROOT / "src" / name).read_text() for name in PARTS)
    for found in re.findall(r"\{\{.*?\}\}", body, re.S):
        if not PLACEHOLDER.fullmatch(found):
            fail(f"malformed placeholder {found!r}")
    body = PLACEHOLDER.sub(expand, body).replace("@@COMMIT@@", commit)
    page = (ROOT / "src" / "shell.html").read_text().replace("<!--BODY-->", body)
    (ROOT / "index.html").write_text(page)
    (ROOT / "out" / "build.log").write_text("\n".join(log) + "\n")
    print(f"index.html: {len(page) // 1024} KB, {len(log)} code blocks, repo commit {commit}")


if __name__ == "__main__":
    main()
