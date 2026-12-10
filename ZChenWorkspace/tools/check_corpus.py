"""检查清洗结果。规格见 ZChenWorkspace/corpus/CLEANING.md 的“校验”一节。

    uv run ZChenWorkspace/tools/check_corpus.py

和 clean_corpus.py 互不调用：读 EPUB、套修补、分剧都在这里另写一遍，而且写得尽量笨。
两份实现不太可能错在同一个地方，对得上才算数。只用标准库。
"""

import csv
import hashlib
import html
import re
import sys
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[1]
REPO = WORKSPACE.parent
EPUB = REPO / "data" / "raw" / "莎士比亚悲剧喜剧全集（朱生豪译本）.epub"
FIXES = WORKSPACE / "corpus" / "fixes.tsv"
MANIFEST = WORKSPACE / "corpus" / "plays.csv"
CLEAN = REPO / "data" / "clean"

SEP, JOIN = "　", "、"
ACT = re.compile(r"(第[一二三四五六七八九十]+幕|序幕|开场诗|开场白|收场白|收场诗)(（[^）]*）)?")
SCENE = re.compile(r"第[一二三四五六七八九十]+场")
NAME = re.compile(r"[一-鿿·]{1,8}")
NOTE = re.compile(r"\[\d+\]")
FORBIDDEN = {"<": "<", ">": ">", "&": "&", " ": "U+00A0", "•": "•", "\t": "Tab",
             "\r": "\\r", "﻿": "BOM"}  # fmt: skip


def strip_tags(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s))


def no_space(s: str) -> str:
    return "".join(c for c in s if not c.isspace())


# ---------- 源文件：读、套修补、分剧 ----------


def source_plays() -> dict[str, dict]:
    """{剧名: {"blocks": 正文各段的纯文字, "bold": 加粗过的词}}，已套用修补。"""
    zf = zipfile.ZipFile(EPUB)
    opf = zf.read("OEBPS/content.opf").decode("utf-8")
    href = {}
    for item in re.findall(r"<item\b[^>]*>", opf):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', item))
        href[a["id"]] = a["href"]
    names = [href[i] for i in re.findall(r'idref="([^"]+)"', opf)]
    docs = {n.split("/")[-1]: zf.read("OEBPS/" + n).decode("utf-8") for n in names}
    head, *rows = FIXES.read_text(encoding="utf-8").splitlines()
    assert head == "file\told\tnew\tnote", "fixes.tsv 的表头不对"
    for row in rows:
        if row.strip() and not row.startswith("#"):
            f, old, new, _ = row.split("\t")
            assert docs[f].count(old) == 1, f"修补对不上：{f} {old!r}"
            docs[f] = docs[f].replace(old, new)

    plays, current = {}, None
    for name, doc in docs.items():
        if not name.endswith(".xhtml") or "TOC" in name or "jiaozhu" in name:
            continue
        h2 = re.search(r"(?s)<h2[^>]*>(.*?)</h2>", doc)
        h2 = no_space(strip_tags(h2.group(1))) if h2 else ""
        if h2 in ("出版说明", "译者自序", "莎翁年谱"):
            current = None
        elif "剧中人物" in doc:
            current = unicodedata.normalize("NFC", h2.replace("•", "·"))
            plays[current] = {"blocks": [], "bold": set()}
        elif current:
            body = doc.split("<body", 1)[1]
            for _, inner in re.findall(r"(?s)<(p|h\d)\b[^>]*>(.*?)</\1>", body):
                text = unicodedata.normalize("NFC", strip_tags(inner))
                if text.strip():
                    plays[current]["blocks"].append(text)
                for b in re.findall(r"(?s)<b\b[^>]*>(.*?)</b>", inner):
                    plays[current]["bold"].update(strip_tags(b).replace("•", "·").split())
    return plays


# ---------- 输出文件：逐行归类 ----------


def classify(lines: list[str]) -> list[str]:
    kinds, after_scene = ["剧名"], False
    for line in lines[1:]:
        if ACT.fullmatch(line):
            kind = "幕"
        elif SCENE.fullmatch(line):
            kind = "场"
        elif after_scene and not line.startswith("【"):
            kind = "地点"
        elif line.startswith("【"):
            kind = "舞台说明"
        elif SEP in line:
            kind = "台词"
        else:
            kind = "续行"
        after_scene = kind == "场"
        kinds.append(kind)
    return kinds


def check_file(title: str, text: str, src: dict, errors: list[str]) -> Counter:
    def err(msg: str) -> None:
        errors.append(f"{title}：{msg}")

    if not text.endswith("\n"):
        err("文件不以换行结尾")
    if not unicodedata.is_normalized("NFC", text):
        err("不是 NFC")
    for ch, label in FORBIDDEN.items():
        if ch in text:
            err(f"出现了 {label}，{text.count(ch)} 处")
    if NOTE.search(text):
        err(f"残留注码：{NOTE.findall(text)[:5]}")
    for m in re.finditer(r" ", text):
        a, b = text[m.start() - 1], text[m.end()]
        if not (a.isascii() and a.isalpha() and b.isascii() and b.isalpha()):
            err(f"半角空格不在拉丁字母之间：{text[m.start() - 8 : m.end() + 8]!r}")
    lines = text[:-1].split("\n")
    if lines[0] != title:
        err(f"第一行应为剧名，实为 {lines[0]!r}")
    if "" in lines:
        err(f"有空行，{lines.count('')} 处")
    kinds = classify(lines)
    for line, kind in zip(lines, kinds):
        if kind != "台词" and SEP in line:
            err(f"{kind}里出现了全角空格：{line[:30]}")
        if kind == "台词":
            label, _, speech = line.partition(SEP)
            if SEP in speech or not speech:
                err(f"台词行的分隔符不对：{line[:30]}")
            for who in label.split(JOIN):
                if not NAME.fullmatch(who):
                    err(f"说话人不像名字：{who!r}｜{line[:30]}")
                elif who not in src["bold"]:
                    err(f"说话人不在白名单：{who!r}｜{line[:30]}")
    for i, kind in enumerate(kinds):
        if kind == "场" and (i + 1 == len(kinds) or kinds[i + 1] not in ("地点", "舞台说明")):
            err(f"第 {i + 1} 行的场标题后面既不是地点也不是舞台说明")
    return Counter(kinds)


def ledger(title: str, text: str, src: dict, errors: list[str]) -> None:
    """字符守恒：清洗前后逐字比较，差额必须都能由规则解释。"""
    before = Counter(no_space("".join(src["blocks"])))
    notes = Counter(no_space("".join(NOTE.findall("".join(src["blocks"])))))
    before.subtract(notes)  # 删注码
    before["·"] += before.pop("•", 0)  # • → ·
    before.update(no_space(title))  # 新加的剧名
    lines = text[:-1].split("\n")
    joins = sum(line.partition(SEP)[0].count(JOIN) for line in lines if SEP in line)
    before[JOIN] += joins  # 多人标签加的顿号
    after = Counter(no_space(text))
    diff = {c: after[c] - before[c] for c in set(after) | set(before) if after[c] != before[c]}
    if diff:
        errors.append(f"{title}：字符对不上账 {dict(sorted(diff.items())[:12])}")


def main() -> int:
    errors: list[str] = []
    rows = list(csv.DictReader(MANIFEST.open(encoding="utf-8")))
    src = source_plays()
    if len(rows) != 23 or len(src) != 23:
        errors.append(f"应有 23 部：清单 {len(rows)}，源文件 {len(src)}")
    extra = {p.name for p in CLEAN.glob("*.txt")} - {r["file"] for r in rows}
    if extra:
        errors.append(f"data/clean 里有清单之外的文件：{sorted(extra)}")

    total: Counter = Counter()
    chars: Counter = Counter()
    print(
        f"{'剧名':<12}{'行':>6}{'台词':>6}{'续行':>6}{'舞台说明':>6}{'场':>4}{'地点':>4}{'字符':>8}"
    )
    for r in rows:
        title, path = r["title"], CLEAN / r["file"]
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != r["sha256"]:
            errors.append(f"{title}：SHA-256 与清单不符")
        text = data.decode("utf-8")
        if len(text) != int(r["chars"]):
            errors.append(f"{title}：字符数与清单不符")
        if title not in src:
            errors.append(f"{title}：源文件里找不到这部戏")
            continue
        kinds = check_file(title, text, src[title], errors)
        ledger(title, text, src[title], errors)

        # 计数对账：和源文件里直接数出来的比
        flat = [no_space(b) for b in src[title]["blocks"]]
        expect = {
            "幕": sum(bool(ACT.fullmatch(b)) for b in flat),
            "场": sum(bool(SCENE.fullmatch(b)) for b in flat),
            "舞台说明": sum(b.startswith("【") for b in flat),
        }
        for k, v in expect.items():
            if kinds[k] != v:
                errors.append(f"{title}：{k} {kinds[k]} 行，源文件里是 {v}")
        if kinds["地点"] != kinds["场"]:
            errors.append(f"{title}：地点 {kinds['地点']} 行，场 {kinds['场']} 个")
        if text.count(SEP) != kinds["台词"]:
            errors.append(f"{title}：全角空格 {text.count(SEP)} 个，台词 {kinds['台词']} 行")
        total.update(kinds)
        chars.update(text)
        print(f"{title:<12}{sum(kinds.values()):>6}{kinds['台词']:>6}{kinds['续行']:>6}"
              f"{kinds['舞台说明']:>6}{kinds['场']:>4}{kinds['地点']:>4}{len(text):>8}")  # fmt: skip

    multi = sum(1 for p in CLEAN.glob("*.txt") for line in p.read_text(encoding="utf-8").split("\n")
                if SEP in line and JOIN in line.partition(SEP)[0])  # fmt: skip
    print(f"\n合计 {sum(total.values()):,} 行：{dict(total)}")
    print(f"字符 {sum(chars.values()):,}，不同字符 {len(chars):,}；多人台词 {multi}；"
          f"、{chars['、']}  ·{chars['·']}  ：{chars['：']}  “{chars['“']}  ”{chars['”']}")  # fmt: skip
    if errors:
        print(f"\n✗ {len(errors)} 处问题：")
        for e in errors:
            print(" ", e)
        return 1
    print("\n✓ 全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
