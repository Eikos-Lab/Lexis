# Ziyang Tan 2026 12 23
############################## Controller ###################################
from dataclasses import dataclass
from src.model.unigram import Unigram

def main():
    state = PipelineState()
    # Corpus | PreTokenizer
    stage_1(state)
    # ByteTokenizer
    stage_2(state)
    # cpp_bpe
    stage_3(state)
    # unigram
    stage_4(state)
    # bigram
    stage_5(state)

@dataclass
class PipelineState:
    initial_vocab_size = 256
    target_vocab_size = 8258
    # after 只用于 assert
    after_s1: str | None = None
    after_s2: str | None = None
    after_s3: list[int] | None = None
    after_s4: Unigram | None = None
    after_s5: str | None = None
    after_s6: str | None = None
    after_s7: str | None = None
############################### STAGE 1 #####################################
import time
from ztan import paths
from src.text.corpus import Corpus
from src.text.pretokenizer import PreTokenizer
from src.text.parser import Parser
from ztan.memory import memory
from src.evaluation.analysis import Analysis

def stage_1(state: PipelineState):
    paths.create_workspace()

    t0 = time.perf_counter()
    m0 = memory()

    # Corpus
    corpora = [Corpus(folder) for folder in (paths.Data.TRAIN, paths.Data.VAL, paths.Data.TEST)]

    t1 = time.perf_counter()
    m1 = memory()

    # Parser
    segments = [
        Parser.parse_documents(list(c.texts.values()), titles=list(c.texts))
        for c in corpora
    ]

    t2 = time.perf_counter()
    m2 = memory()

    # PreTokenizer
    files = (paths.Pretokenized.TRAIN, paths.Pretokenized.VAL, paths.Pretokenized.TEST)
    pieces = [
        PreTokenizer.split_segments(parts, path=path)
        for parts, path in zip(segments, files, strict=True)
    ]

    t3 = time.perf_counter()
    m3 = memory()

    # Consistency
    state.after_s1 = "".join(text for c in corpora for text in c.texts.values())
    assert state.after_s1 == "".join(p for group in pieces for p in group if isinstance(p, str))

    te = time.perf_counter()
    me = memory()
    print(f"Stage 1: {te - t0:.4f} s | {me - m0:.2f} MiB")
    print(f"       Corpus      : {t1 - t0:.4f} s | {m1 - m0:.2f} MiB")
    print(f"       Parser      : {t2 - t1:.4f} s | {m2 - m1:.2f} MiB")
    print(f"       PreTokenizer: {t3 - t2:.4f} s | {m3 - m2:.2f} MiB")
    print(f"       Consistency : {te - t3:.4f} s | {me - m3:.2f} MiB")

############################### STAGE 2 #####################################
from src.text.tokenizer import ByteTokenizer

def stage_2(state: PipelineState):
    t0 = time.perf_counter()
    m0 = memory()

    # ByteTokenizer
    ByteTokenizer.encode_pre(paths.Pretokenized.TRAIN, path=paths.BYTE.TRAIN)
    ByteTokenizer.encode_pre(paths.Pretokenized.TEST, path=paths.BYTE.TEST)
    ByteTokenizer.encode_pre(paths.Pretokenized.VAL, path=paths.BYTE.VAL)

    t1 = time.perf_counter()
    m1 = memory()

    # Consistency
    train_byte_tokens = ByteTokenizer.decode(paths.BYTE.TRAIN)
    state.after_s2 = (
        train_byte_tokens + ByteTokenizer.decode(paths.BYTE.VAL) + ByteTokenizer.decode(paths.BYTE.TEST)
    )
    if state.after_s1 is not None:
        assert state.after_s1 == state.after_s2
        state.after_s1 = None  # 立刻释放引用、回收内存，因为 state 是可变对象（引用传参
    state.after_s2 = train_byte_tokens

    te = time.perf_counter()
    me = memory()
    print(f"Stage 2: {te - t0:.4f} s | {me - m0:.2f} MiB")
    print(f"       ByteTokenizer: {t1 - t0:.4f} s | {m1 - m0:.2f} MiB")
    print(f"       Consistency  : {te - t1:.4f} s | {me - m1:.2f} MiB")

############################### STAGE 3 #####################################
from src.bpe.bpe import BPE
import msgpack

def stage_3(state: PipelineState):

    t0 = time.perf_counter()
    m0 = memory()

    # BPE
    bpe = BPE(paths.BYTE.TRAIN, 256)
    cpp_bpe_time = bpe.train(8258, path=paths.BPE.MERGES)

    t1 = time.perf_counter()
    m1 = memory()

    # Consistency
    vocab = BPE.vocabulary(paths.BPE.MERGES, path=paths.BPE.VOCAB)
    encoded_tokens = bpe.get_tokens()
    if state.after_s2 is not None:
        assert state.after_s2 == bpe.decode(encoded_tokens, vocab)
        state.after_s2 = None
    bpe_size = bpe.vocab_size()
    del bpe

    # 训练集直接用 C++ 的结果，验证集和测试集只应用已有规则。
    # 对于非 n元 取用 plain 训练
    state.after_s3 = Parser.restore(
        encoded_tokens, vocab_size=bpe_size,
        plain_path=paths.FINAL.TRAIN_TOKENS_PLAIN,
        structure_path=paths.FINAL.TRAIN_TOKENS_STRUCTURE,
    )[0]
    del encoded_tokens
    for source, plain_path, structure_path in (
            (paths.BYTE.VAL, paths.FINAL.VAL_TOKENS_PLAIN, paths.FINAL.VAL_TOKENS_STRUCTURE),
            (paths.BYTE.TEST, paths.FINAL.TEST_TOKENS_PLAIN, paths.FINAL.TEST_TOKENS_STRUCTURE),
    ):
        encoded = BPE.encode(source, paths.BPE.MERGES)
        assert BPE.decode(encoded, vocab) == ByteTokenizer.decode(source)
        Parser.restore(encoded, vocab_size=bpe_size,
                       plain_path=plain_path, structure_path=structure_path)

    te = time.perf_counter()
    me = memory()

    print(f"Stage 3: {te - t0:.4f} s | {me - m0:.2f} MiB")
    print(f"       cpp_bpe       : {cpp_bpe_time:.4f} s | {m1 - m0:.2f} MiB")
    print(f"       Check & Export: {te - t1:.4f} s | {me - m1:.2f} MiB")

############################### STAGE 4 #####################################
# from src.model.unigram import Unigram

def stage_4(state: PipelineState):

    if state.after_s3 is None:
        state.after_s3 = msgpack.unpackb(paths.FINAL.TRAIN_TOKENS_PLAIN.read_bytes())

    t0 = time.perf_counter()
    m0 = memory()

    unigram_model = Unigram(state.target_vocab_size)
    unigram_model.train(state.after_s3)

    t1 = time.perf_counter()
    m1 = memory()

    length = 50
    temperature = 1.0
    BPE.decode(unigram_model.generate(length, temperature), paths.BPE.VOCAB)
    state.after_s4 = unigram_model

    t2 = time.perf_counter()
    m2 = memory()

    val_tokens = msgpack.unpackb(paths.FINAL.VAL_TOKENS_PLAIN.read_bytes())
    unigram_cross_entrpy = Analysis.cross_entrpy(unigram_model, val_tokens)

    te = time.perf_counter()
    me = memory()

    print(f"Stage 4: {te - t0:.4f} s | {me - m0:.2f} MiB")
    print(f"       Unigram Train       : {t1 - t0:.4f} s | {m1 - m0:.2f} MiB")
    print(f"       Generate & Decode   : {t2 - t1:.4f} s | {m2 - m1:.2f} MiB")
    print(f"       Cross Entropy Cal   : {te - t2:.4f} s | {me - m2:.2f} MiB")
    print(f"       Length & Temperature: {length}, {temperature}")
    print(f"       Unigram Cross Entrpy: {unigram_cross_entrpy:.4f}")
    print(f"       VAL_PPL             : {2 ** unigram_cross_entrpy:.4f}")

############################### STAGE 5 #####################################
from src.model.bigram import Bigram

def stage_5(state: PipelineState):

    if state.after_s3 is None:
        state.after_s3 = msgpack.unpackb(paths.FINAL.TRAIN_TOKENS_PLAIN.read_bytes())

    t0 = time.perf_counter()
    m0 = memory()

    bigram_model = Bigram(state.after_s4)
    bigram_model.train(state.after_s3)

    t1 = time.perf_counter()
    m1 = memory()

    length = 50
    temperature = 1.0
    state.after_s5 = BPE.decode(bigram_model.generate(257, length, temperature), paths.BPE.VOCAB)

    t2 = time.perf_counter()
    m2 = memory()

    val_tokens = msgpack.unpackb(paths.FINAL.VAL_TOKENS_PLAIN.read_bytes())
    bigram_cross_entrpy = Analysis.cross_entrpy(bigram_model, val_tokens)

    te = time.perf_counter()
    me = memory()

    print(f"Stage 5: {te - t0:.4f} s | {me - m0:.2f} MiB")
    print(f"       Bigram Train        : {t1 - t0:.4f} s | {m1 - m0:.2f} MiB")
    print(f"       Generate & Decode   : {t2 - t1:.4f} s | {m2 - m1:.2f} MiB")
    print(f"       Cross Entropy Cal   : {te - t2:.4f} s | {me - m2:.2f} MiB")
    print(f"       Length & Temperature: {length}, {temperature}")
    print(f"       Bigram Cross Entrpy : {bigram_cross_entrpy:.4f}")
    print(f"       VAL_PPL             : {2 ** bigram_cross_entrpy:.4f}")


if __name__ == "__main__":
    main()

