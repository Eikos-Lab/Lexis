"""corpus.py：切场规则用小样例测；划分用真实剧本测（没有 data/clean 时跳过）。"""

import pytest

from corpus import CLEAN, PARTS, documents, labelled_scenes, load_plays, load_split, scenes

HAS_DATA = any(CLEAN.glob("*.txt"))
needs_data = pytest.mark.skipif(not HAS_DATA, reason="没有 data/clean，先运行清洗")

PLAY = (
    "某剧\n开场诗\n【致辞者上。\n诗一行，\n"
    "第一幕\n第一场\n地点\n甲　台词一。\n"
    "第二场\n乙　台词二。\n"
    "开场诗\n诗二行。\n第二幕\n第一场\n丙　台词三。\n"
    "收场诗（致辞）\n诗三行。\n"
)


def test_scenes_prologue_and_epilogue():
    got = [(s.key, s.text) for s in scenes("某剧", PLAY)]
    assert got == [
        (
            ("某剧", "第一幕", "第一场"),
            "某剧\n开场诗\n【致辞者上。\n诗一行，\n第一幕\n第一场\n地点\n甲　台词一。\n",
        ),
        (("某剧", "第一幕", "第二场"), "第二场\n乙　台词二。\n"),
        (
            ("某剧", "第二幕", "第一场"),
            "开场诗\n诗二行。\n第二幕\n第一场\n丙　台词三。\n收场诗（致辞）\n诗三行。\n",
        ),
    ]


def test_scenes_induction_counts_as_an_act():
    text = "剧\n序幕\n第一场\n甲　一。\n第二场\n乙　二。\n第一幕\n第一场\n丙　三。\n"
    got = [(s.key, s.text) for s in scenes("剧", text)]
    assert got == [
        (("剧", "序幕", "第一场"), "剧\n序幕\n第一场\n甲　一。\n"),
        (("剧", "序幕", "第二场"), "第二场\n乙　二。\n"),
        (("剧", "第一幕", "第一场"), "第一幕\n第一场\n丙　三。\n"),
    ]


def test_scenes_join_back_without_final_newline():
    text = "剧\n第一幕\n第一场\n甲　一。\n第二场\n乙　二。"
    assert "".join(s.text for s in scenes("剧", text)) == text


def test_header_inside_a_line_is_not_a_boundary():
    text = "剧\n第一幕\n第一场\n甲　第二场戏要开始了。\n乙　好。\n"
    assert len(scenes("剧", text)) == 1


@pytest.mark.parametrize("text", ["剧\n甲　没有场。\n", "剧\n第一场\n甲　没有幕。\n"])
def test_scenes_rejects_malformed_play(text):
    with pytest.raises(ValueError):
        scenes("剧", text)


TWO_PLAYS = {
    "甲剧": "甲剧\n第一幕\n第一场\n甲　一。\n第二场\n乙　二。\n第三场\n丙　三。\n",
    "乙剧": "乙剧\n第一幕\n第一场\n丁　四。\n",
}
TWO_SPLIT = {
    ("甲剧", "第一幕", "第一场"): "train",
    ("甲剧", "第一幕", "第二场"): "val",
    ("甲剧", "第一幕", "第三场"): "train",
    ("乙剧", "第一幕", "第一场"): "test",
}


def test_documents_per_part():
    assert documents("train", TWO_PLAYS, TWO_SPLIT) == [
        "甲剧\n第一幕\n第一场\n甲　一。\n第三场\n丙　三。\n"
    ]
    assert documents("val", TWO_PLAYS, TWO_SPLIT) == ["第二场\n乙　二。\n"]
    assert documents("test", TWO_PLAYS, TWO_SPLIT) == [TWO_PLAYS["乙剧"]]


def test_documents_rejects_unknown_part():
    with pytest.raises(ValueError):
        documents("dev", TWO_PLAYS, TWO_SPLIT)


@pytest.mark.parametrize(
    "split",
    [
        {k: v for k, v in TWO_SPLIT.items() if k[2] != "第三场"},  # 缺一场
        {**TWO_SPLIT, ("丙剧", "第一幕", "第一场"): "train"},  # 多一场
    ],
)
def test_split_must_match_scenes(split):
    with pytest.raises(ValueError):
        labelled_scenes(TWO_PLAYS, split)


@pytest.mark.parametrize(
    "rows",
    [
        "甲剧\t第一幕\t第一场\tdev\n",
        "甲剧\t第一幕\t第一场\ttrain\n甲剧\t第一幕\t第一场\tval\n",
    ],
)
def test_load_split_rejects_bad_rows(tmp_path, rows):
    path = tmp_path / "split.tsv"
    path.write_text("play\tact\tscene\tsplit\n" + rows, encoding="utf-8")
    with pytest.raises(ValueError):
        load_split(path)


@needs_data
def test_real_plays_cut_into_454_scenes_that_join_back():
    plays = load_plays()
    assert len(plays) == 23
    total = 0
    for name, text in plays.items():
        sc = scenes(name, text)
        assert "".join(s.text for s in sc) == text
        assert len({s.key for s in sc}) == len(sc)
        total += len(sc)
    assert total == 454


@needs_data
def test_real_special_structures():
    plays = load_plays()
    shrew = scenes("驯悍记", plays["驯悍记"])
    assert shrew[0].key == ("驯悍记", "序幕", "第一场")
    troilus = scenes("特洛伊罗斯与克瑞西达", plays["特洛伊罗斯与克瑞西达"])
    assert "\n开场白\n" in troilus[0].text
    romeo = {s.key[1:]: s for s in scenes("罗密欧与朱丽叶", plays["罗密欧与朱丽叶"])}
    assert romeo[("第一幕", "第一场")].text.startswith("罗密欧与朱丽叶\n开场诗\n")
    assert romeo[("第二幕", "第一场")].text.startswith("开场诗\n")
    ending = scenes("终成眷属", plays["终成眷属"])[-1]
    assert "\n收场诗（饰国王者向观众致辞）\n" in ending.text


@needs_data
def test_real_split():
    rows = labelled_scenes()
    by_play: dict[str, list[str]] = {}
    for s, part in rows:
        by_play.setdefault(s.play, []).append(part)
    for play, parts in by_play.items():
        if play in ("麦克白", "第十二夜"):
            assert set(parts) == {"test"}, play
        else:
            assert parts.count("val") == 1 and set(parts) == {"train", "val"}, play
    assert [len(documents(p)) for p in PARTS] == [21, 21, 2]
    total = sum(len(t) for t in load_plays().values())
    assert sum(len(d) for p in PARTS for d in documents(p)) == total
