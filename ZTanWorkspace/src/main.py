import math
import time
from pprint import pprint

from numpy.ma.extras import average
from sympy import false
from sympy.physics.units.definitions.dimension_definitions import information

from corpus import Corpus
from tokenizer import CharacterTokenizer
from tokenizer import BPETokenizer
from cpp.src.test import BOUNDARY
import cpp
from collections import Counter
import unicodedata
from bpe import BPE

corpus = Corpus()

tokens_documents: list[list[int]] = []
character_tokenizer = CharacterTokenizer.from_corpus(corpus)

for t in corpus.texts.values():
    tokens_documents.append(character_tokenizer.encode(t))

tokens: list[int] = []

for t in tokens_documents:
    tokens.extend(t)
    tokens.append(BOUNDARY)

# print(bpe.max()) #4258
vocab_size = corpus.vocab_size()
target_vocab_size = 8258

# C++
t0 = time.perf_counter()

bpe = cpp.BPE(tokens)

t1 = time.perf_counter()

cpp_merges = bpe.train(vocab_size, target_vocab_size)

t2 = time.perf_counter()

print(f"初始化: {t1 - t0:.4f} s")
print(f"纯训练: {t2 - t1:.4f} s")
print(f"总耗时: {t2 - t0:.4f} s")


# Benchmark
print(f"语料长度: {len(tokens):,}")
print(f"初始词表: {vocab_size:,}")
print(f"目标词表: {target_vocab_size:,}")
print(f"实际词表: {vocab_size + len(cpp_merges):,}")
print(f"合并轮数: {len(cpp_merges):,}")

bpe_tokenizer = BPETokenizer(character_tokenizer, cpp_merges)
# print(bpe_tokenizer.char_tokenizer.decoder)
vocab = bpe_tokenizer.vocabularies()
new_vocab: dict[int, str] = {}
for k, v in vocab.items():
    if k >= 4259:
        new_vocab[k] = v
# print(new_vocab)

def analyze_vocab(
    vocab: dict[int, str],
) -> dict[str, object]:
    information : dict[str, object] = {}

    # 平均 token 长度
    # 最大 Token 长度
    # 各长度的 Token 数量
    # 包含换行符的比例
    vocab_size = len(vocab.values())
    average_token_length = 0
    max_token_length = len(max(vocab.values(), key=len))
    num_of_lengths: list[int] = [0] * int(max_token_length)
    cc_rate = 0
    po_rate = 0
    hanzi_rate = 0
    hanzi_tokens: list[str] = []
    for v in vocab.values():
        average_token_length += len(v)
        num_of_lengths[len(v) - 1] += 1
        if "\n" in v:
            cc_rate += 1
        if any(unicodedata.category(c).startswith("P") for c in v):
            po_rate += 1
        if all("\u4e00" <= c <= "\u9fff" for c in v):
            hanzi_rate += 1
            hanzi_tokens.append(v)

    average_token_length /= vocab_size
    cc_rate /= vocab_size
    po_rate /= vocab_size
    hanzi_rate /= vocab_size
    hanzi_tokens.sort(key=len, reverse=True)

    information["词表大小"] = vocab_size
    information["平均token长度"] = average_token_length
    information["最大token长度"] = max_token_length
    information["各长度的token 数量"] = num_of_lengths
    information["包含换行符的比例"] = cc_rate
    information["包含标点符号的比例"] = po_rate
    information["完全由汉字组成的比例"] = hanzi_rate
    information["最长的30个纯汉字token"] = hanzi_tokens[:30]

    return information


pprint(analyze_vocab(new_vocab))

encoded_tokens = bpe.get_tokens()

# print(len(BPE.decode(encoded_tokens, cpp_merges)))

vocab = bpe_tokenizer.vocabularies()
decoded_tokens = "".join(
    vocab[et] for et in encoded_tokens
    if et != -1
)

print(len(decoded_tokens))
print(len("".join(t for t in corpus.texts.values())))

def analyze_tokens(
        encoded_tokens: list[int],
        decoded_tokens: str,
        vocab: dict[int, str]
)->dict[str, object]:
    information: dict[str, object] = {}
    frequency = Counter(
        t for t in encoded_tokens
        if t != BOUNDARY
    )

    frequency_most_common = [
        (k, vocab[k], count)
        for k, count in frequency.most_common(30)
    ]

    tokens_unused = [
        (k, vocab[k])
        for k in set(vocab) - set(frequency)
    ]


    reduction = 1 - frequency.total() / len(decoded_tokens)
    chars_per_token = len(decoded_tokens) / frequency.total()

    information["最终token总数"] = frequency.total()
    information["实际使用词表大小"] = len(frequency)
    information["未使用token总数"] = len(vocab) - len(frequency)
    information["词表利用率"] = len(frequency) / len(vocab)
    information["平均字符数/token"] = chars_per_token
    information["压缩率"] = reduction
    information["最高频的30个token"] = frequency_most_common
    information["未使用的token"] = tokens_unused


    return information

pprint(analyze_tokens(encoded_tokens, decoded_tokens, vocab))

frequency = Counter(
    t for t in encoded_tokens
    if t != BOUNDARY
)

def entropy(frequency: Counter[int]) -> dict[str, object]:
    information: dict[str, object] = {}
    H: float = 0.0
    token_type_num = len(frequency)
    average_rate = 1 / token_type_num
    H_Max: float = -math.log2(average_rate) * average_rate * token_type_num
    total = frequency.total()

    for k, v in frequency.items():
        rate = v / total
        H += -math.log2(rate) * rate

    information["实际信息熵(H)bit"] = H
    information["理论最大熵(H_max)bit"] = H_Max
    information["归一化信息熵(H/H_max)bit"] = H / H_Max
    information["困惑度(PPL)"] = 2 ** H

    return information

pprint(entropy(frequency))




# for i in range(vocab_size, vocab_size + 50):
#     print(f"{i:5d} | {vocab[i]!r}")
# longest = sorted(vocab.items(), key=lambda x: -len(x[1]))
#
# for k, v in longest[:30]:
#     print(f"{k:5d} | {len(v):3d} | {v!r}")


# Python
# start = time.perf_counter()
#
# py_merges = BPE.train(tokens_documents, vocab_size, target_vocab_size)
#
# elapsed_2 = time.perf_counter() - start
# print(f"Py  耗时:  {elapsed_2:.4f} s")
# print(f"C++ 加速比: {elapsed_2 / (t1 + t2):.2f}x")


# cpp.test();

