import time
from pprint import pprint

from corpus import Corpus
from src.analysis import Analysis
from src.bigram import Bigram
from src.unigram import Unigram
from tokenizer import CharacterTokenizer
from tokenizer import BPETokenizer
from cpp.src.test import BOUNDARY
import cpp

# Corpus
corpus = Corpus()

tokens_documents: list[list[int]] = []
character_tokenizer = CharacterTokenizer.from_corpus(corpus)
for t in corpus.texts.values():
    tokens_documents.append(character_tokenizer.encode(t))

tokens: list[int] = []

for t in tokens_documents:
    tokens.extend(t)
    tokens.append(BOUNDARY)

# C++ Training
vocab_size = corpus.vocab_size()
target_vocab_size = 8258
t0 = time.perf_counter()

bpe = cpp.BPE(tokens)

t1 = time.perf_counter()

cpp_merges = bpe.train(vocab_size, target_vocab_size)

t2 = time.perf_counter()

print(f"初始化: {t1 - t0:.4f} s")
print(f"纯训练: {t2 - t1:.4f} s")
print(f"总耗时: {t2 - t0:.4f} s")
print(f"语料长度: {len(tokens):,}")
print(f"初始词表: {vocab_size:,}")
print(f"目标词表: {target_vocab_size:,}")
print(f"实际词表: {vocab_size + len(cpp_merges):,}")
print(f"合并轮数: {len(cpp_merges):,}")

# decode 是否能复原语料
bpe_tokenizer = BPETokenizer(character_tokenizer, cpp_merges)
vocab = bpe_tokenizer.vocabularies()
encoded_tokens = bpe.get_tokens()
decoded_tokens = "".join(
    vocab[et] for et in encoded_tokens
    if et != -1
)
assert decoded_tokens == "".join(t for t in corpus.texts.values())


# Analysis BPE Result
analysis: Analysis = Analysis(vocab, vocab_size, encoded_tokens, decoded_tokens)

# pprint(analysis.analyze_bpe_vocab())
# pprint(analysis.analyze_tokens())

# Unigram
unigram = Unigram(encoded_tokens)
generated = unigram.generate(200)
# print(bpe_tokenizer.decode(generated))

# Bigram
bigram_model = Bigram()
bigram_model.train(encoded_tokens, print_training_time=True)
print(analysis.analyze_bigram(bigram_model))

# for temperature in [0, 0.5, 0.8, 1.0, 1.3]:
#     result = bigram_model.generate(
#         start=character_tokenizer.encoder["我"],
#         length=200,
#         temperature=temperature
#     )
#
#     print(f"\nTemperature = {temperature}")
#     print(bpe_tokenizer.decode(result))






















