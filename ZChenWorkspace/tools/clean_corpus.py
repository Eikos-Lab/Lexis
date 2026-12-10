"""清洗乙本 EPUB，得到 data/clean/ 下 23 部剧本的 txt。规格见 ZChenWorkspace/corpus/CLEANING.md。

    uv run ZChenWorkspace/tools/clean_corpus.py          # 清洗：写 data/clean、data/extra、ZChenWorkspace/corpus/plays.csv
    uv run ZChenWorkspace/tools/clean_corpus.py --scan   # 只扫描，列出可疑之处和建议的修补，不写文件

直接读 EPUB 这个 zip，不依赖解压出来的目录。只用标准库。

流程：读 EPUB → 套修补 → 按书脊顺序把文件分到各部戏 → 每个 <p>/<hN> 拆成段落 →
逐段归类（标题、地点、舞台说明、台词、续行）→ 写文件和清单。
扫描出的问题（漏标的说话人、挤在一行的几段台词、没有台词的说话人）没在
fixes.tsv 里处理掉之前，清洗会报错退出，不会产出带病的语料。
"""

import argparse
import csv
import hashlib
import html
import io
import re
import sys
import unicodedata
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[1]
REPO = WORKSPACE.parent
EPUB = REPO / "data" / "raw" / "莎士比亚悲剧喜剧全集（朱生豪译本）.epub"
EPUB_SHA256 = "751dc9d5e2a24e2c25aeb4c74b329873716d8a7d2f529de32e29e7dc64ac4a35"
FIXES = WORKSPACE / "corpus" / "fixes.tsv"
MANIFEST = WORKSPACE / "corpus" / "plays.csv"
CLEAN = REPO / "data" / "clean"
EXTRA = REPO / "data" / "extra"

SEP = "　"  # 说话人后面的分隔符
JOIN = "、"  # 几个人同说一句时，名字之间
WS = " \t\n\r　 "  # 源文件里出现的各种空白
WS_RUN = re.compile(f"[{WS}]+")

ACT = re.compile(r"(第[一二三四五六七八九十]+幕|序幕|开场诗|开场白|收场白|收场诗)(（[^）]*）)?")
SCENE = re.compile(r"第[一二三四五六七八九十]+场")
NOTE = re.compile(r"\[\d+\]")  # 注码
NAME = re.compile(r"[一-鿿·]{1,8}")  # 说话人名字的字形：1～8 个汉字或间隔号
STOPS = "，。！？；：、"  # 名字后的空白若紧跟这些标点，就不是“名字＋台词”
# 名字＋空白＋正文。出现在行首是“说话人”，出现在句末标点后面多半是挤进来的另一段台词。
NAME_AT_START = re.compile(f"^({NAME.pattern})[{WS}]+(?=[^{WS}{STOPS}])")
NAME_AFTER_STOP = re.compile(f"(?<=[。！？；…—）】])({NAME.pattern})[{WS}]+(?=[^{WS}{STOPS}])")
BLOCK = re.compile(r"(?s)<(p|h[1-6])\b[^>]*>(.*?)</\1\s*>")  # 段落和标题，按文档顺序
TAG = re.compile(r"<(/?)([A-Za-z][\w:-]*)[^>]*>")
FRONT = ("出版说明", "译者自序", "莎翁年谱")


class CorpusError(Exception):
    pass


# ---------- 读 EPUB、套修补 ----------


def read_epub(path: Path = EPUB) -> dict[str, str]:
    """按书脊顺序返回 {文件名: xhtml}，文件名不带目录，如 1Section0004.xhtml。"""
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != EPUB_SHA256:
        raise CorpusError(f"乙本的 SHA-256 不对：{path}")
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        opf = zf.read("OEBPS/content.opf").decode("utf-8")
        href = {}
        for m in re.finditer(r"<item\b([^>]*)>", opf):
            attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', m.group(1)))
            href[attrs["id"]] = attrs["href"]
        spine = [href[i] for i in re.findall(r'<itemref\b[^>]*\bidref="([^"]+)"', opf)]
        return {
            h.rsplit("/", 1)[-1]: zf.read("OEBPS/" + h).decode("utf-8")
            for h in spine
            if h.endswith(".xhtml")
        }


@dataclass
class Fix:
    file: str
    old: str
    new: str
    note: str


def load_fixes(path: Path = FIXES) -> list[Fix]:
    """读修补账本：Tab 分隔四列 file/old/new/note，第一行是表头，# 开头的行是注释。"""
    if not path.exists():
        return []
    head, *rows = path.read_text(encoding="utf-8").splitlines()
    if head.split("\t") != ["file", "old", "new", "note"]:
        raise CorpusError(f"{path.name} 的表头应为 file/old/new/note")
    fixes = []
    for n, line in enumerate(rows, start=2):
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != 4:
            raise CorpusError(f"{path.name} 第 {n} 行应有 4 列，实有 {len(parts)} 列")
        fixes.append(Fix(*parts))
    return fixes


def apply_fixes(docs: dict[str, str], fixes: list[Fix]) -> dict[str, str]:
    """按顺序套用修补。old 在文件里必须恰好出现一次，否则报错。"""
    docs = dict(docs)
    for fx in fixes:
        if fx.file not in docs:
            raise CorpusError(f"修补指向不存在的文件：{fx.file}")
        n = docs[fx.file].count(fx.old)
        if n != 1:
            raise CorpusError(f"修补对不上：{fx.file} 里 {fx.old!r} 出现 {n} 次，应为 1 次")
        docs[fx.file] = docs[fx.file].replace(fx.old, fx.new, 1)
    return docs


# ---------- 文字处理 ----------


def latin(c: str) -> bool:
    return c.isalpha() and ord(c) < 0x250


def norm(s: str) -> str:
    """编码统一：NFC；•（项目符号）改成 ·（间隔号），连同两边多出的空白。"""
    s = unicodedata.normalize("NFC", s)
    return re.sub(f"[{WS}]*•[{WS}]*", "·", s)


def squash(s: str, keep: str = "", log: list[str] | None = None) -> str:
    """去掉首尾空白。行内空白：两个拉丁字母之间留一个半角空格，其余换成 keep（默认删掉）。

    log 不为 None 时，把删掉的每一处连同上下文记进去，供扫描时过目。
    """
    s = s.strip(WS)

    def repl(m: re.Match) -> str:
        if latin(s[m.start() - 1]) and latin(s[m.end()]):
            return " "
        if log is not None and not keep:
            log.append(f"{s[max(0, m.start() - 8) : m.start()]}␣{s[m.end() : m.end() + 8]}")
        return keep

    return WS_RUN.sub(repl, s)


def flat(s: str) -> str:
    return WS_RUN.sub("", s)


def segments(inner: str) -> list[tuple[str, bool]]:
    """把一个段落拆成 (文字, 是否加粗) 的片段，顺手删掉注码。

    注码有五种写法：<sup>&nbsp;<a>[24]</a></sup>、<sup>[<a>28]</a></sup>、
    <a><sup>[6]</sup></a>、<a id="jz7">[7]</a>，以及前面多一个空格的。
    先拿掉 <a>、<sup> 这两种标签，[n] 就连在一起了，再按文字删。
    不能整个 <sup> 删掉：有一处 <sup> 里装的是“[14]，”，逗号是朱生豪的。
    """
    inner = re.sub(r"</?(?:a|sup)\b[^>]*>", "", inner)
    inner = NOTE.sub("", inner)
    out, bold, pos = [], 0, 0
    for m in TAG.finditer(inner):
        out.append((inner[pos : m.start()], bold > 0))
        closing, name = m.group(1), m.group(2).lower()
        if name in ("b", "strong") and not m.group(0).endswith("/>"):
            bold = max(0, bold - 1) if closing else bold + 1
        pos = m.end()
    out.append((inner[pos:], bold > 0))
    return [(t, b) for t, b in ((norm(html.unescape(t)), b) for t, b in out) if t]


@dataclass
class Para:
    file: str
    raw: str  # 段落的原始 xhtml（标签之间的部分），生成修补时要用
    text: str  # 全部文字，空白未处理
    label: list[str]  # 开头加粗的名字；不以加粗名字开头时为空
    rest: str  # 名字之后的文字，空白未处理


def parse_para(file: str, inner: str) -> Para | None:
    """拆出开头加粗的名字。

    加粗部分按空白切开，从头取合乎名字字形的；遇到不像名字的（如“（旁白）”，
    或者被一起加粗的台词），从那里起都算台词。
    """
    segs = segments(inner)
    text = "".join(t for t, _ in segs)
    if not text.strip(WS):
        return None
    lead = 0  # 开头连续的“加粗或纯空白”片段
    while lead < len(segs) and (segs[lead][1] or not segs[lead][0].strip(WS)):
        lead += 1
    if not any(b for _, b in segs[:lead]):
        return Para(file, inner, text, [], text)
    bold = "".join(t for t, _ in segs[:lead])
    after = "".join(t for t, _ in segs[lead:])
    label, cut = [], len(bold)
    for m in re.finditer(f"[^{WS}]+", bold):
        if not NAME.fullmatch(m.group()):
            cut = m.start()
            break
        label.append(m.group())
    return Para(file, inner, text, label, bold[cut:] + after)


def parse_doc(file: str, xhtml: str) -> list[Para]:
    body = xhtml.split("<body", 1)[-1]
    return [p for m in BLOCK.finditer(body) if (p := parse_para(file, m.group(2)))]


def h2(xhtml: str) -> str:
    m = re.search(r"(?s)<h2\b[^>]*>(.*?)</h2>", xhtml)
    return squash(norm(html.unescape(re.sub(r"<[^>]+>", "", m.group(1))))) if m else ""


# ---------- 分剧 ----------


@dataclass
class Play:
    title: str
    cast: list[Para]  # 人物表所在文件的段落
    files: list[str] = field(default_factory=list)  # 正文文件，按书脊顺序


def split_book(docs: dict[str, str]) -> tuple[list[Play], dict[str, list[Para]]]:
    """按书脊顺序把文件分到各部戏。人物表文件开始一部新戏，序言、年谱另放。"""
    plays: list[Play] = []
    front: dict[str, list[Para]] = {}
    current: Play | None = None
    for name, xhtml in docs.items():
        if name.endswith("TOC.xhtml") or "jiaozhu" in name:
            continue
        title = h2(xhtml)
        if title in FRONT:
            front.setdefault(title, parse_doc(name, xhtml))  # 五册各一份，内容相同，留第一份
            current = None
        elif "剧中人物" in xhtml:
            current = Play(title, parse_doc(name, xhtml))
            plays.append(current)
        elif current is None:
            raise CorpusError(f"{name} 不属于任何一部戏")
        else:
            current.files.append(name)
    return plays, front


# ---------- 转换一部戏 ----------

NOTE_KINDS = ("并进说话人的名字", "单独成段的说话人", "删掉的行内空白")


@dataclass
class Result:
    lines: list[str]
    problems: list[str] = field(default_factory=list)  # 必须在 fixes.tsv 里处理掉的
    notes: dict[str, list[str]] = field(default_factory=lambda: {k: [] for k in NOTE_KINDS})


def convert(title: str, paras: list[Para]) -> Result:
    """把一部戏的段落转成行。行的种类见 CLEANING.md 的行文法。"""
    res = Result([title])
    after_scene = False
    pending: Para | None = None  # 单独成段的说话人，等着和下一行并成一行
    # 白名单：本剧里加粗过、后面跟着台词的名字
    known = {n for p in paras if p.label and p.rest.strip(WS) for n in p.label}

    def check_inside(text: str, p: Para) -> None:
        for m in NAME_AFTER_STOP.finditer(text):
            res.problems.append(
                f"挤在一行的几段台词：{p.file}：…{text[max(0, m.start() - 10) : m.end() + 10]}"
            )

    def speech(label: list[str], rest: str, p: Para) -> str:
        rest = rest.strip(WS)
        while m := NAME_AT_START.match(rest):  # 同说的人，后面的名字常常没加粗
            if m.group(1) not in known:
                res.problems.append(
                    f"说话人后面还有名字：{p.file}：{JOIN.join(label)}　{rest[:20]}"
                )
                break
            label = [*label, m.group(1)]
            res.notes["并进说话人的名字"].append(f"{p.file}：{JOIN.join(label)}")
            rest = rest[m.end() :]
        check_inside(rest, p)
        return JOIN.join(label) + SEP + squash(rest, log=res.notes["删掉的行内空白"])

    for p in paras:
        f = flat(p.text)
        heading = ACT.fullmatch(f) or SCENE.fullmatch(f)
        label_only = bool(p.label) and not p.rest.strip(WS) and not heading and not after_scene
        if pending and (label_only or heading or f.startswith("【") or p.label):
            res.problems.append(f"说话人后面没有台词：{pending.file}：{JOIN.join(pending.label)}")
            pending = None
        if heading:
            res.lines.append(f)
            after_scene = bool(SCENE.fullmatch(f))
        elif after_scene and not f.startswith("【"):  # 地点
            res.lines.append(squash(p.text, log=res.notes["删掉的行内空白"]))
            after_scene = False
        elif f.startswith("【"):
            check_inside(p.text.strip(WS), p)
            res.lines.append(squash(p.text, log=res.notes["删掉的行内空白"]))
            after_scene = False
        elif label_only:  # 说话人单独一段，下面接诗：和下一行并成一行
            res.notes["单独成段的说话人"].append(f"{p.file}：{JOIN.join(p.label)}")
            pending = p
        elif p.label:
            res.lines.append(speech(p.label, p.rest, p))
        elif pending:
            res.lines.append(speech(pending.label, p.text, p))
            pending = None
        else:  # 续行
            text = p.text.strip(WS)
            if m := NAME_AT_START.match(text):
                res.problems.append(f"漏标的说话人：{p.file}：{m.group(1)}　{text[m.end() :][:30]}")
            check_inside(text, p)
            res.lines.append(squash(text, log=res.notes["删掉的行内空白"]))
    if pending:
        res.problems.append(f"说话人后面没有台词：{pending.file}：{JOIN.join(pending.label)}")
    return res


def extra_lines(paras: list[Para]) -> list[str]:
    """参考文本（序言、年谱、人物表）：逐段一行，行内空白保留成一个全角空格。"""
    return [squash(p.text, keep=SEP) for p in paras]


# ---------- 扫描时给出的建议修补 ----------


def shortest_unique(doc: str, raw: str, start: int, min_len: int) -> str | None:
    """从 raw[start:] 起，取在 doc 里恰好出现一次的最短片段（至少 min_len 个字符）。"""
    for k in range(min_len, len(raw) - start + 1):
        old = raw[start : start + k]
        if "\t" in old or "\n" in old:
            return None
        if doc.count(old) == 1:
            return old
    return None


def suggest_bold(doc: str, file: str, raw: str, name: str) -> str:
    """漏标的说话人：在名字外面加 <b>。"""
    i = raw.find(name)
    old = shortest_unique(doc, raw, i, len(name) + 1)
    if old is None:
        return f"# 无法自动生成：{file} {name}"
    return "\t".join([file, old, f"<b>{name}</b>{old[len(name) :]}", "说话人没加粗"])


RAW_WS = r"(?:[ 　 ]|&nbsp;)+"
SPLIT_AT = re.compile(f"([。！？；…—）】])({NAME.pattern})({RAW_WS})(?=[^ 　 &{STOPS}])")


def suggest_split(doc: str, file: str, raw: str) -> list[str]:
    """挤在一行的几段台词：在句末标点后面断开，另起一段，名字加粗。"""
    rows = []
    for m in SPLIT_AT.finditer(raw):
        old = shortest_unique(doc, raw, m.start(), m.end() - m.start() + 1)
        if old is None:
            rows.append(f"# 无法自动生成：{file} {m.group(2)}")
            continue
        stop, name, rest = m.group(1), m.group(2), old[len(m.group(1)) + len(m.group(2)) :]
        new = f"{stop}</p><p><b>{name}</b>{rest}"
        rows.append(f"{file}\t{old}\t{new}\t几段台词挤在一行，拆开")
    return rows


# ---------- 主流程 ----------


def build(docs: dict[str, str]) -> tuple[list[tuple[Play, Result]], dict[str, list[Para]]]:
    plays, front = split_book(docs)
    out = []
    for play in plays:
        paras = [p for f in play.files for p in parse_doc(f, docs[f])]
        out.append((play, convert(play.title, paras)))
    return out, front


def write(results: list[tuple[Play, Result]], front: dict[str, list[Para]]) -> None:
    (EXTRA / "人物表").mkdir(parents=True, exist_ok=True)
    CLEAN.mkdir(parents=True, exist_ok=True)
    for stale in [*CLEAN.glob("*.txt"), *(EXTRA / "人物表").glob("*.txt")]:
        stale.unlink()
    rows = []
    for play, res in results:
        text = "\n".join(res.lines) + "\n"
        data = text.encode("utf-8")
        (CLEAN / f"{play.title}.txt").write_bytes(data)
        rows.append([f"{play.title}.txt", play.title, len(text), hashlib.sha256(data).hexdigest()])
        cast = extra_lines(play.cast)[1:]  # 第一行是剧名
        (EXTRA / "人物表" / f"{play.title}.txt").write_bytes(("\n".join(cast) + "\n").encode())
    for title, paras in front.items():
        if title != "出版说明":
            (EXTRA / f"{title}.txt").write_bytes(("\n".join(extra_lines(paras)) + "\n").encode())
    with MANIFEST.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["file", "title", "chars", "sha256"])
        w.writerows(rows)


def scan(docs: dict[str, str], results: list[tuple[Play, Result]]) -> None:
    for kind in NOTE_KINDS:
        items = [(p.title, x) for p, r in results for x in r.notes[kind]]
        print(f"\n== {kind}：{len(items)} 处（过目即可）")
        for title, x in items:
            print(f"  {title}｜{x}")
    problems = [x for _, r in results for x in r.problems]
    print(f"\n== 必须处理：{len(problems)} 处")
    for x in problems:
        print(" ", x)
    print("\n== 建议的修补（核对后再贴进 fixes.tsv）")
    for play, _ in results:
        for f in play.files:
            for p in parse_doc(f, docs[f]):
                if not p.label and (m := NAME_AT_START.match(p.text.strip(WS))):
                    print(suggest_bold(docs[f], f, p.raw, m.group(1)))
                if NAME_AFTER_STOP.search(p.text):
                    print(*suggest_split(docs[f], f, p.raw), sep="\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", action="store_true", help="只扫描，列出可疑之处，不写文件")
    args = ap.parse_args()
    try:
        docs = apply_fixes(read_epub(), load_fixes())
        results, front = build(docs)
    except CorpusError as e:
        print("✗", e)
        return 1
    if args.scan:
        scan(docs, results)
        return 0
    problems = [x for _, r in results for x in r.problems]
    if problems:
        print(f"✗ 还有 {len(problems)} 处没在 fixes.tsv 里处理，先跑 --scan 看看：")
        for x in problems[:20]:
            print(" ", x)
        return 1
    write(results, front)
    total = sum(len("\n".join(r.lines)) + 1 for _, r in results)
    print(f"清洗完成：{len(results)} 部，共 {total:,} 个字符 → {CLEAN.relative_to(REPO)}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
