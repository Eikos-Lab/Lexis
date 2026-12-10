"""清洗的黄金样例：源文件里真实出现过的写法 → 应得的行。片段都摘自乙本。"""

import pytest
from clean_corpus import CorpusError, Fix, apply_fixes, convert, parse_doc


def run(*paras: str):
    return convert("剧名", parse_doc("t.xhtml", "<body>" + "".join(paras) + "</body>"))


def lines(*paras: str) -> list[str]:
    res = run(*paras)
    assert res.problems == []
    return res.lines[1:]


def problems(*paras: str) -> list[str]:
    return [p.split("：")[0] for p in run(*paras).problems]


def test_scene_location_direction_speech():
    assert lines(
        '<h3 class="sigil_not_in_toc">第一幕</h3>',
        '<p><b><span style="font-size: 1em;">第一场</span><br/></b></p>',
        "<p><b>艾尔西诺；城堡前的露台</b></p>",
        "<p><i>【弗兰西斯科立台上守望。勃那多自对面上。</i></p>",
        "<p><b>勃那多　</b>那边是谁？</p>",
        "<p><b>弗兰西斯科</b>　不，你先回答我；站住，告诉我你是什么人。</p>",
    ) == [
        "第一幕",
        "第一场",
        "艾尔西诺；城堡前的露台",
        "【弗兰西斯科立台上守望。勃那多自对面上。",
        "勃那多　那边是谁？",
        "弗兰西斯科　不，你先回答我；站住，告诉我你是什么人。",
    ]


def test_note_markers_all_forms():
    assert lines(
        '<p><b>安东尼</b>　七十五个德拉克马<sup>&nbsp;<a href="x" id="jz24">[24]</a></sup>。</p>',
        '<p><b>甲</b>　普鲁图斯的喜剧不嫌其太轻浮<sup>[<a href="x" id="jz28">28]</a></sup>。</p>',
        '<p><b>甲</b>　复仇<a href="x" id="jz6"><sup>[6]</sup></a>的天神们</p>',
        '<p><b>甲</b>　即使涅斯托<a id="jz4">[4]</a>发誓</p>',
        "<p><i>【爱文斯乔装林神萨特<sup>[14]，</sup>毕斯托尔扮小妖。</i></p>",
    ) == [
        "安东尼　七十五个德拉克马。",
        "甲　普鲁图斯的喜剧不嫌其太轻浮。",
        "甲　复仇的天神们",
        "甲　即使涅斯托发誓",
        "【爱文斯乔装林神萨特，毕斯托尔扮小妖。",  # <sup> 里的逗号是朱生豪的，要留
    ]


def test_whitespace_after_speaker_is_one_ideographic_space():
    assert lines(
        "<p><b>甲　</b> 　那边是谁？</p>",
        "<p><b>甲</b>&nbsp; 正是。</p>",
        "<p><b>甲</b>正是。</p>",
    ) == ["甲　那边是谁？", "甲　正是。", "甲　正是。"]


def test_multiple_speakers_joined_with_dunhao():
    b = 'style="font-size: 1em;"'
    assert lines(
        f"<p><b>麦克德夫</b> <b {b}>麦克白</b> <b {b}>列诺克斯　</b> <span>啊，可怕！</span></p>",
        "<p><b>康华尔</b>　你好。</p>",
        "<p><b>奥本尼</b>　康华尔　（合）　陛下息怒。</p>",  # 第二个名字没加粗，但本剧加粗过
    ) == [
        "麦克德夫、麦克白、列诺克斯　啊，可怕！",
        "康华尔　你好。",
        "奥本尼、康华尔　（合）陛下息怒。",
    ]


def test_bold_that_is_not_a_name_goes_back_to_the_speech():
    assert lines("<p><b>爱德伽　（旁白）</b>可怜的汤姆。</p>") == ["爱德伽　（旁白）可怜的汤姆。"]


def test_verse_continuation_lines():
    assert lines(
        "<p><b>路歇斯　</b>那万恶的摩尔人艾伦，必须受到他应得的惩罚。</p>",
        "<p>　从今起惩前毖后，把政事重新整顿，</p>",
        "<p>&nbsp;不要让女色谗言，动摇了邦基国本。（同下。）</p>",
    ) == [
        "路歇斯　那万恶的摩尔人艾伦，必须受到他应得的惩罚。",
        "从今起惩前毖后，把政事重新整顿，",
        "不要让女色谗言，动摇了邦基国本。（同下。）",
    ]


def test_speaker_alone_on_a_line_merges_with_the_next():
    assert lines(
        "<p><b>伶甲　</b></p>",
        "<p><i>那老王正在气喘吁吁，</i></p>",
        "<p><i>　在希腊人的重围中苦战；</i></p>",
    ) == ["伶甲　那老王正在气喘吁吁，", "在希腊人的重围中苦战；"]


def test_bullet_becomes_middle_dot():
    assert lines("<p><b>甲</b>　泰特斯• 安德洛尼克斯来了。</p>") == [
        "甲　泰特斯·安德洛尼克斯来了。"
    ]


def test_inner_whitespace_kept_only_between_latin_letters():
    assert lines(
        "<p><b>路森修</b>　这儿，小姐：Hac ibat Simois；hic&nbsp; est Sigeia tellus．</p>",
        "<p><b>甲</b>　狄歇斯·勃鲁托斯不喜欢 &nbsp; &nbsp; &nbsp; 你；</p>",
    ) == [
        "路森修　这儿，小姐：Hac ibat Simois；hic est Sigeia tellus．",
        "甲　狄歇斯·勃鲁托斯不喜欢你；",
    ]


def test_epilogue_heading():
    assert lines("<p><b>收场诗（饰国王者向观众致辞）</b></p>", "<p>袍笏登场本是虚，</p>") == [
        "收场诗（饰国王者向观众致辞）",
        "袍笏登场本是虚，",
    ]


def test_problems_that_must_go_through_fixes():
    assert problems('<p class="x">狄米特律斯　不要把西徐亚和野心的罗马相比。</p>') == [
        "漏标的说话人"
    ]
    assert problems("<p><b>勃鲁托斯　</b>喂，站住！口令！兵士甲　站住！</p>") == [
        "挤在一行的几段台词"
    ]
    assert problems("<p><i>【一哥特人上。哥特人　将军，罗马差了一个人来。</i></p>") == [
        "挤在一行的几段台词"
    ]
    assert problems("<p><b>波洛涅</b>斯　嗳哟，它真的像一头骆驼。</p>") == ["说话人后面还有名字"]
    assert problems(
        "<p><b>菲莉妮娅　</b></p>",
        "<p><b>泰门</b>　有，有，有，我有足够的金子。</p>",
    ) == ["说话人后面没有台词"]


def test_not_a_speaker_when_punctuation_follows_the_gap():
    assert (
        lines("<p><b>甲</b>　我们跟着赫卡忒</p>", "<p>我们跟着赫卡忒 ，</p>")[-1]
        == "我们跟着赫卡忒，"
    )


def test_fix_must_match_exactly_once():
    docs = {"a.xhtml": "<p>甲　乙</p><p>甲　丙</p>"}
    assert apply_fixes(docs, [Fix("a.xhtml", "甲　乙", "<b>甲</b>　乙", "")])["a.xhtml"].startswith(
        "<p><b>甲</b>"
    )
    with pytest.raises(CorpusError):
        apply_fixes(docs, [Fix("a.xhtml", "甲　", "<b>甲</b>　", "")])  # 出现两次
    with pytest.raises(CorpusError):
        apply_fixes(docs, [Fix("a.xhtml", "丁", "", "")])  # 一次都没有
