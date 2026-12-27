# Ziyang Tan 2026 12 23
############################### STAGE 1 #####################################
import time
from ztan import paths
from itertools import chain
from src.text.corpus import Corpus
from src.text.pretokenizer import PreTokenizer

paths.create_workspace()

s1_c0 = time.perf_counter()

# Corpus
corpus_train = Corpus(paths.Data.TRAIN)
corpus_test = Corpus(paths.Data.TEST)
corpus_val = Corpus(paths.Data.VAL)

s1_c1 = time.perf_counter()

# PreTokenizer
pretokenized_train = PreTokenizer.split_documents(corpus_train.texts,path=paths.Pretokenized.TRAIN)
pretokenized_test = PreTokenizer.split_documents(corpus_test.texts,path=paths.Pretokenized.TEST)
pretokenized_val = PreTokenizer.split_documents(corpus_val.texts,path=paths.Pretokenized.VAL)

s1_c2 = time.perf_counter()

# Consistency
before_s1: str = "".join(chain(
    corpus_train.texts.values(),
    corpus_test.texts.values(),
    corpus_val.texts.values()
))
after_s1: str = "".join(chain.from_iterable(chain(
    pretokenized_train,
    pretokenized_test,
    pretokenized_val
)))
assert before_s1 == after_s1
del before_s1

del corpus_train
del corpus_test
del corpus_val
del pretokenized_train
del pretokenized_test
del pretokenized_val

s1_e = time.perf_counter()
print(f"Stage 1: {s1_e - s1_c0:.4f} s")
print(f"       Corpus     : {s1_c1 - s1_c0:.4f} s")
print(f"       Tokenizer  : {s1_c2 - s1_c1:.4f} s")
print(f"       Consistency: {s1_e - s1_c2:.4f} s")

############################### STAGE 2 #####################################
from src.text.tokenizer import ByteTokenizer

s2_c0 = time.perf_counter()

# ByteTokenizer
ByteTokenizer.encode_pre(paths.Pretokenized.TRAIN, path=paths.BYTE.TRAIN)
ByteTokenizer.encode_pre(paths.Pretokenized.TEST, path=paths.BYTE.TEST)
ByteTokenizer.encode_pre(paths.Pretokenized.VAL, path=paths.BYTE.VAL)

s2_c1 = time.perf_counter()

# Consistency
after_s2: str = ByteTokenizer.decode(paths.BYTE.TRAIN) + ByteTokenizer.decode(paths.BYTE.TEST) + ByteTokenizer.decode(paths.BYTE.VAL)
assert after_s1 == after_s2

del after_s1

s2_e = time.perf_counter()
print(f"Stage 2: {s2_e - s2_c0:.4f} s")
print(f"       ByteTokenizer: {s2_c1 - s2_c0:.4f} s")
print(f"       Consistency  : {s2_e - s2_c1:.4f} s")

############################### STAGE 3 #####################################
from src.bpe.bpe import BPE


s3_c0 = time.perf_counter()

# BPE
bpe = BPE(paths.BYTE.TRAIN, 256)
cpp_bpe_time = bpe.train(8258)

s3_e = time.perf_counter()

print(f"Stage 3: {s3_e - s3_c0:.4f} s")
print(f"       cpp_bpe: {cpp_bpe_time:.4f} s")
# print(f"       Consistency  : {s2_e - s2_c1:.4f} s")





#
# tokens_documents: list[list[int]] = []
# character_tokenizer = CharacterTokenizer.from_corpus(corpus)
# for t in corpus.texts.values():
#     tokens_documents.append(character_tokenizer.encode(t))
#
# tokens: list[int] = []
#
# for t in tokens_documents:
#     tokens.extend(t)
#     tokens.append(BOUNDARY)
#
# # C++ Training
# vocab_size = corpus.vocab_size()
# target_vocab_size = 8258
# t0 = time.perf_counter()
#
# bpe = cpp.BPE(tokens)
#
# t1 = time.perf_counter()
#
# cpp_merges = bpe.train(vocab_size, target_vocab_size)
#
# t2 = time.perf_counter()
#
# print(f"初始化: {t1 - t0:.4f} s")
# print(f"纯训练: {t2 - t1:.4f} s")
# print(f"总耗时: {t2 - t0:.4f} s")
# print(f"语料长度: {len(tokens):,}")
# print(f"初始词表: {vocab_size:,}")
# print(f"目标词表: {target_vocab_size:,}")
# print(f"实际词表: {vocab_size + len(cpp_merges):,}")
# print(f"合并轮数: {len(cpp_merges):,}")
#
# # decode 是否能复原语料
# bpe_tokenizer = BPETokenizer(character_tokenizer, cpp_merges)
# vocab = bpe_tokenizer.vocabularies()
# encoded_tokens = bpe.get_tokens()
# decoded_tokens = "".join(
#     vocab[et] for et in encoded_tokens
#     if et != -1
# )
# assert decoded_tokens == "".join(t for t in corpus.texts.values())
#
#
# # Analysis BPE Result
# analysis: Analysis = Analysis(vocab, vocab_size, encoded_tokens, decoded_tokens)
#
# # pprint(analysis.analyze_bpe_vocab())
# # pprint(analysis.analyze_tokens())
#
# # Unigram
# unigram = Unigram(encoded_tokens)
# generated = unigram.generate(200)
# # print(bpe_tokenizer.decode(generated))
#
# # Bigram
# bigram_model = Bigram()
# bigram_model.train(encoded_tokens, print_training_time=True)
# print(analysis.analyze_bigram(bigram_model))
#
# # for temperature in [0, 0.5, 0.8, 1.0, 1.3]:
# #     result = bigram_model.generate(
# #         start=character_tokenizer.encoder["我"],
# #         length=200,
# #         temperature=temperature
# #     )
# #
# #     print(f"\nTemperature = {temperature}")
# #     print(bpe_tokenizer.decode(result))
#

























#
