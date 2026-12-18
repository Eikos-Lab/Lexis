import time
from pprint import pprint

from corpus import Corpus
from tokenizer import CharacterTokenizer
from tokenizer import BPETokenizer
from cpp.src.test import BOUNDARY
import cpp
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
    if k > 4259:
        new_vocab[k] = v
print(new_vocab)

def analyze_vocab(
    vocab: dict[int, str],
    base_vocab_size: int
) -> dict:




analyze_vocab(new_vocab, bpe.max())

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

