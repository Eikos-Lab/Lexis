"""tokenizer.py：BasicTokenizer 的训练、编码、解码。"""

import pytest
from tokenizer import BasicTokenizer

from corpus import CLEAN, load_plays

HAS_DATA = any(CLEAN.glob("*.txt"))

TEXT = (
    "葛罗斯特　什么时候我才能够登上山顶？\n"
    "爱德伽　您现在正在一步步上去；瞧这路多么难走。\n"
    "葛罗斯特　我觉得这地面是很平的。\n"
    "爱德伽　陡峭得可怕呢；听！那不是海水的声音吗？\n"
    "葛罗斯特　不，我真的听不见。\n"
)


def trained(text: str = TEXT, vocab_size: int = 256 + 40) -> BasicTokenizer:
    tok = BasicTokenizer()
    tok.train(text, vocab_size)
    return tok


def test_wikipedia_example():
    # 维基百科 BPE 词条的例子：aa→Z、ab→Y、ZY→X
    # 第二轮 (256,97) 和 (97,98) 都是 2 次，平局取编号最小的 (97,98)
    tok = BasicTokenizer()
    tok.train("aaabdaaabac", 256 + 3)
    assert tok.merges == {(97, 97): 256, (97, 98): 257, (256, 257): 258}
    assert tok.encode("aaabdaaabac") == [258, 100, 258, 97, 99]
    assert tok.decode([258, 100, 258, 97, 99]) == "aaabdaaabac"


def test_vocab_holds_the_bytes_of_each_token():
    tok = BasicTokenizer()
    tok.train("aaabdaaabac", 256 + 3)
    assert tok.vocab[97] == b"a"
    assert tok.vocab[258] == b"aaab"
    assert len(tok.vocab) == 259


def test_untrained_tokenizer_uses_raw_bytes():
    tok = BasicTokenizer()
    assert tok.encode("我") == [230, 136, 145]
    assert tok.decode([230, 136, 145]) == "我"


def test_vocab_size_256_means_no_merges():
    tok = trained(vocab_size=256)
    assert tok.merges == {}
    assert tok.encode("你好") == list("你好".encode())


def test_training_compresses_the_training_text():
    tok = trained()
    assert len(tok.merges) == 40
    assert len(tok.encode(TEXT)) < len(TEXT.encode("utf-8"))


@pytest.mark.parametrize(
    "text",
    [
        "",
        "我",
        TEXT,
        "葛罗斯特　我觉得你的话像样得多啦。",  # 训练里没有的句子
        "Hamlet 哈姆雷特 1603 😉\n\t（下。）",  # 英文、数字、emoji、制表符
    ],
    ids=["empty", "one-char", "train-text", "unseen-line", "mixed"],
)
def test_round_trip(text):
    tok = trained()
    assert tok.decode(tok.encode(text)) == text


def test_decode_broken_utf8_gives_replacement_char():
    tok = trained()
    assert tok.decode([229]) == "�"  # 229 只是一个汉字的第一个字节


def test_train_again_starts_over():
    tok = trained()
    tok.train("aaabdaaabac", 256 + 3)
    assert tok.merges == {(97, 97): 256, (97, 98): 257, (256, 257): 258}
    assert sorted(tok.vocab) == list(range(259))  # 键只能是 0…258，没有上一次留下的


def test_train_stops_when_nothing_left_to_merge():
    # "ab" 合并一次就只剩一个 token，再要 9 次也没有可合并的对了
    tok = BasicTokenizer()
    tok.train("ab", 256 + 10)
    assert tok.merges == {(97, 98): 256}
    assert tok.encode("ab") == [256]


@pytest.mark.skipif(not HAS_DATA, reason="没有 data/clean，先运行清洗")
def test_round_trip_on_unseen_play():
    plays = load_plays()
    tok = trained(plays["李尔王"][:2000], 256 + 30)
    unseen = plays["麦克白"][:3000]
    assert tok.decode(tok.encode(unseen)) == unseen
