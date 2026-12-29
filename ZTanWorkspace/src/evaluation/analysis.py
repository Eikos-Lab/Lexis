import math
import unicodedata
from collections import Counter
import cpp

from src.bpe.bpe import BPE
from src.model.unigram import Unigram
from src.text.parser import Special
from src.text.pretokenizer import BOUNDARY
from src.model.bigram import Bigram


class Analysis:

    @staticmethod
    def analyze_bpe_new_pairs(new_vocab: dict[int, bytes]) -> dict[str, object]:
        information: dict[str, object] = {}

        str_values = [v.decode("utf-8", errors="replace") for v in new_vocab.values()]

        vocab_size = len(str_values)
        average_token_length = 0
        max_token_length = len(max(str_values, key=len))
        num_of_lengths: list[int] = [0] * int(max_token_length)
        cc_rate = 0
        po_rate = 0
        hanzi_rate = 0
        hanzi_tokens: list[str] = []
        for v in str_values:
            average_token_length += len(v)
            num_of_lengths[len(v) - 1] += 1
            if "\n" in v:
                cc_rate += 1
            if any(unicodedata.category(c).startswith("P") for c in v):
                po_rate += 1
            if v and all("\u4e00" <= c <= "\u9fff" for c in v):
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

    @staticmethod
    def analyze_tokens(encoded_tokens: list[int], vocab: dict[int, bytes]) -> dict[str, object]:
        information: dict[str, object] = {}
        frequency = Counter(
            t for t in encoded_tokens
            if t != BOUNDARY
        )

        # 解码后用于计算原始字符数（与原 self.decoded_tokens 对齐）
        decoded_text = BPE.decode(encoded_tokens, vocab)

        frequency_most_common = [
            (k, vocab[k].decode("utf-8", errors="replace"), count)
            for k, count in frequency.most_common(30)
        ]

        tokens_unused = [
            (k, vocab[k].decode("utf-8", errors="replace"))
            for k in set(vocab) - set(frequency)
        ]

        reduction = 1 - frequency.total() / len(decoded_text)
        chars_per_token = len(decoded_text) / frequency.total()

        information["最终token总数"] = frequency.total()
        information["实际使用词表大小"] = len(frequency)
        information["未使用token总数"] = len(vocab) - len(frequency)
        information["词表利用率"] = len(frequency) / len(vocab)
        information["平均字符数/token"] = chars_per_token
        information["压缩率"] = reduction
        information["最高频的30个token"] = frequency_most_common
        information["未使用的token"] = tokens_unused

        return information

    @staticmethod
    def analyze_model(model: Bigram) -> dict[str, object]:
        information: dict[str, object] = {}

        information["有效相邻组合总次数"] = sum(model.get_total().values()) # 确认训练数据规模
        information["不同相邻组合数量"] = i2 = sum(len(c) for c in model.get_count().values()) # 衡量模型存储规模
        information["只出现一次的组合数量"] = i3 = sum(1 for c in model.get_count().values() for cs in c.values() if cs == 1) # 衡量数据稀疏程度
        information["只出现一次的组合占比"] = i3 / i2 # 衡量低频组合比例
        information["仅有一种后继的前驱数量"] = sum(1 for c in model.get_count().values() if len(c) == 1) # 衡量确定性转移
        information["平均后继种类数量"] = i2 / len(model.get_count()) # 衡量分支规模
        information["不同组合的平均出现次数"] = sum(cs for c in model.get_count().values() for cs in c.values()) / i2 # 衡量分支规模
        information["后继种类最多的10个token"] = Counter({t: len(c) for t, c in model.get_count().items()}).most_common(10) # 寻找高计算成本节点

        return information

    @staticmethod
    def cross_entrpy(model: Bigram | Unigram, actual_tokens):
        if not actual_tokens:
            return 0.0
        total_log_prob = 0.0
        context: list[int] = []
        for i in range(len(actual_tokens)):
            if i == Special.DOC_BOUNDARY:
                continue
            token = actual_tokens[i]
            # 计算模型对于当前实际出现 token 的预测概率
            prob: float = model.predict(context, token)
            total_log_prob += -math.log2(max(prob, 1e-12))
            context.append(token)
        return total_log_prob / len(actual_tokens)

    @staticmethod
    def train_lam(model: Bigram | Unigram, actual_tokens):
        # cpp.GD.gradient()
        ...
