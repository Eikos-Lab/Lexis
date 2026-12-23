"""tokenizer.py：RegexTokenizer（先按正则切块，合并只在块内进行）。"""

import re

import pytest
from tokenizer import CJK_SPLIT_PATTERN, BasicTokenizer, RegexTokenizer

from corpus import CLEAN, load_plays

HAS_DATA = any(CLEAN.glob("*.txt"))

TEXT = (
    "葛罗斯特　什么时候我才能够登上山顶？\n"
    "爱德伽　您现在正在一步步上去；瞧这路多么难走。\n"
    "葛罗斯特　我觉得这地面是很平的。\n"
    "爱德伽　陡峭得可怕呢；听！那不是海水的声音吗？\n"
    "葛罗斯特　不，我真的听不见。\n"
)
ASCII = r"[a-z]+|[^a-z]"  # 测试用的小规则：小写字母连成一块，其他字符各自一块
WHOLE = r"[\s\S]+"  # 整段文本只有一块，相当于不切
DIGITS = r"[0-9]{1,2}|[^0-9]"  # 数字两位一组，其他字符各自一块


def trained(pattern=CJK_SPLIT_PATTERN, text=TEXT, vocab_size=256 + 60):
    tok = RegexTokenizer(pattern)
    tok.TRAIN(text, vocab_size)
    return tok


def chunk_bytes(pattern, text):
    return [c.encode("utf-8") for c in re.findall(pattern, text)]


def test_is_a_basic_tokenizer():
    assert issubclass(RegexTokenizer, BasicTokenizer)
    tok = RegexTokenizer(ASCII)
    assert tok.pattern == ASCII
    assert tok.merges == {}
    assert len(tok.vocab) == 256
    assert RegexTokenizer().pattern == CJK_SPLIT_PATTERN  # 不传规则时默认用 CJK


def test_cjk_pattern():
    assert re.findall(CJK_SPLIT_PATTERN, "裘力斯·凯撒　什么？\nOK") == [
        "裘力斯·凯撒",
        "　",
        "什么",
        "？",
        "\n",
        "O",
        "K",
    ]


def test_pair_counts_add_up_over_chunks():
    # 块是 ab / , / ab / , / cd：(a,b) 在两块里各出现一次，合计 2 次，最多
    # (b,",") 跨了块，不算；只数最后一块的话会先合并 (c,d)
    tok = RegexTokenizer(ASCII)
    tok.TRAIN("ab,ab,cd", 256 + 2)
    assert tok.merges == {(97, 98): 256, (99, 100): 257}


def test_ties_go_to_the_smallest_pair():
    # (b,a) 先出现，(a,b) 编号更小，两者都是 1 次：取 (a,b)，跟字典插入顺序无关
    tok = RegexTokenizer(ASCII)
    tok.train("ba,ab", 256 + 1)
    assert tok.merges == {(97, 98): 256}


def test_no_token_spans_two_chunks():
    tok = trained()
    chunks = chunk_bytes(CJK_SPLIT_PATTERN, TEXT)
    for idx in tok.merges.values():
        token = tok.vocab[idx]
        assert any(token in c for c in chunks), token.decode("utf-8", errors="replace")


def test_basic_tokenizer_does_span_chunks():
    # 对照：同样的文本不切块，就会合出跨块的 token，比如“葛罗斯特　”
    tok = BasicTokenizer()
    tok.TRAIN(TEXT, 256 + 60)
    chunks = chunk_bytes(CJK_SPLIT_PATTERN, TEXT)
    assert any(not any(tok.vocab[i] in c for c in chunks) for i in tok.merges.values())


def test_whole_text_pattern_equals_basic():
    basic = BasicTokenizer()
    basic.TRAIN(TEXT, 256 + 60)
    tok = trained(WHOLE)
    assert tok.merges == basic.merges
    assert tok.encode(TEXT) == basic.encode(TEXT)


def test_encode_splits_before_merging():
    # 数字两位一组（GPT-4 是三位一组）。训练时 (2,3) 在块 "23" 里学到了；
    # 编码 "1234" 时块是 "12" / "34"，2 和 3 分在两块，不能合并
    tok = RegexTokenizer(DIGITS)
    tok.TRAIN("23,23,23", 256 + 1)
    assert tok.merges == {(50, 51): 256}
    assert tok.encode("23") == [256]
    assert tok.encode("1234") == [49, 50, 51, 52]


@pytest.mark.parametrize("pattern", [CJK_SPLIT_PATTERN, WHOLE], ids=["cjk", "whole"])
@pytest.mark.parametrize(
    "text",
    [
        "",
        "我",
        TEXT,
        "葛罗斯特　我觉得你的话像样得多啦。",
        "Hamlet 哈姆雷特 1603 😉\n\t（下。）",
    ],
    ids=["empty", "one-char", "train-text", "unseen-line", "mixed"],
)
def test_round_trip(pattern, text):
    tok = trained(pattern)
    assert tok.decode(tok.encode(text)) == text


def test_empty_text_and_vocab_256():
    tok = trained(text="", vocab_size=256 + 10)
    assert tok.merges == {}
    assert tok.encode("") == []
    tok = trained(vocab_size=256)
    assert tok.merges == {}
    assert tok.encode("你好") == list("你好".encode())


def test_train_again_starts_over():
    tok = trained(ASCII)
    tok.TRAIN("ab,ab,cd", 256 + 2)
    assert tok.merges == {(97, 98): 256, (99, 100): 257}
    assert sorted(tok.vocab) == list(range(258))


def test_save_and_load(tmp_path):
    tok = trained()
    tok._save(tmp_path / "cjk")
    loaded = RegexTokenizer(CJK_SPLIT_PATTERN)
    loaded.load(tmp_path / "cjk.model")
    assert loaded.merges == tok.merges
    assert loaded.encode(TEXT) == tok.encode(TEXT)


@pytest.mark.skipif(not HAS_DATA, reason="没有 data/clean，先运行清洗")
def test_round_trip_on_unseen_play():
    plays = load_plays()
    tok = trained(CJK_SPLIT_PATTERN, plays["李尔王"][:2000], 256 + 30)
    unseen = plays["麦克白"][:3000]
    assert tok.decode(tok.encode(unseen)) == unseen
