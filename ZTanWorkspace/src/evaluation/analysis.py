import unicodedata
from collections import Counter

from src.text.pretokenizer import BOUNDARY
from src.model.bigram import Bigram


class Analysis:
    def __init__(self, vocab, corpus_vocab_size, encoded_tokens, decoded_tokens):
        self.vocab: dict[int, str] = vocab
        self.corpus_vocab_size: int = corpus_vocab_size
        self.encoded_tokens: list[int] = encoded_tokens
        self.decoded_tokens: str = decoded_tokens
        self.new_vocab: dict[int, str] = {}
        for k, v in vocab.items():
            if k >= self.corpus_vocab_size:
                self.new_vocab[k] = v

    def analyze_bpe_vocab(self) -> dict[str, object]:
        information: dict[str, object] = {}

        # 平均 token 长度
        # 最大 Token 长度
        # 各长度的 Token 数量
        # 包含换行符的比例
        vocab_size = len(self.new_vocab.values())
        average_token_length = 0
        max_token_length = len(max(self.new_vocab.values(), key=len))
        num_of_lengths: list[int] = [0] * int(max_token_length)
        cc_rate = 0
        po_rate = 0
        hanzi_rate = 0
        hanzi_tokens: list[str] = []
        for v in self.new_vocab.values():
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

    def analyze_tokens(self) -> dict[str, object]:
        information: dict[str, object] = {}
        frequency = Counter(
            t for t in self.encoded_tokens
            if t != BOUNDARY
        )

        frequency_most_common = [
            (k, self.vocab[k], count)
            for k, count in frequency.most_common(30)
        ]

        tokens_unused = [
            (k, self.vocab[k])
            for k in set(self.vocab) - set(frequency)
        ]

        reduction = 1 - frequency.total() / len(self.decoded_tokens)
        chars_per_token = len(self.decoded_tokens) / frequency.total()

        information["最终token总数"] = frequency.total()
        information["实际使用词表大小"] = len(frequency)
        information["未使用token总数"] = len(self.vocab) - len(frequency)
        information["词表利用率"] = len(frequency) / len(self.vocab)
        information["平均字符数/token"] = chars_per_token
        information["压缩率"] = reduction
        information["最高频的30个token"] = frequency_most_common
        information["未使用的token"] = tokens_unused

        return information

    def analyze_bigram(self, model: Bigram) -> dict[str, object]:
        information: dict[str, object] = {}

        information["有效相邻组合总次数"] = sum(model.__totals.values()) # 确认训练数据规模
        information["不同相邻组合数量"] = i2 = sum(len(c) for c in model.__counts.values()) # 衡量模型存储规模
        information["只出现一次的组合数量"] = i3 = sum(1 for c in model.__counts.values() for cs in c.values() if cs == 1) # 衡量数据稀疏程度
        information["只出现一次的组合占比"] = i3 / i2 # 衡量低频组合比例
        information["仅有一种后继的前驱数量"] =  sum(1 for c in model.__counts.values() if len(c) == 1) # 衡量确定性转移
        information["平均后继种类数量"] =  i2 / len(model.__counts) # 衡量分支规模
        information["不同组合的平均出现次数"] = sum(cs for c in model.__counts.values() for cs in c.values()) / i2 # 衡量分支规模
        information["后继种类最多的10个token"] =  Counter({t: len(c) for t, c in model.__counts.items()}).most_common(10) # 寻找高计算成本节点
        information["条件熵"] = model.conditional_entropy # 衡量训练集不确定性
        information["困惑度"] = model.ppl # 衡量等效选择数量

        return information
