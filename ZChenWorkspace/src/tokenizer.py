from bpe import get_stats,merge
import re

CJK_SPLIT_PATTERN = r'[\u4e00-\u9fff·]+|[^\u4e00-\u9fff·]'


class BasicTokenizer:
    def __init__(self) -> None:
        self.merges: dict[tuple[int,int],int] = {}
        self.vocab: dict[int,bytes] = {i: bytes([i]) for i in range(256)}

    def train(self,text,vocab_size,verbose=False):
        merge_num = vocab_size - 256
        ids = list(text.encode("utf-8"))
        
        self.merges = {}
        self.vocab = {i:bytes([i]) for i in range(256)}
        for i in range(merge_num):
            stats = get_stats(ids)
            if stats == {}:
                break
            pair = max(stats,key=stats.get)
            idx = 256 + i
            if verbose:
                print(f"merging {pair} into new token {idx}")
            ids = merge(ids,pair,idx)
            self.merges[pair] = idx
            self.vocab[idx] = self.vocab[pair[0]] + self.vocab[pair[1]]

    def decode(self,ids):
        text_bytes = b"".join([self.vocab[idx] for idx in ids])
        text = text_bytes.decode("utf-8",errors="replace")

        return text

    def encode(self,text):
        tokens = list(text.encode("utf-8"))
        while len(tokens) >= 2:
            stats = get_stats(tokens)
            pair = min(stats,key = lambda p: self.merges.get(p,float("inf")))
            if pair not in self.merges:
                break
            tokens = merge(tokens,pair,self.merges[pair])

        return tokens

    def save(self, prefix):
        """
        prefix.model(load 用，每行一次合并）
        prefix.vocab(给人看)
        """
        with open(f"{prefix}.model", "w", encoding="utf-8") as f:
            f.write("lexis bpe v1\n")
            for p0, p1 in self.merges:
                f.write(f"{p0} {p1}\n")
        with open(f"{prefix}.vocab", "w", encoding="utf-8") as f:
            for idx, token in self.vocab.items():
                f.write(f"{idx}\t{token.decode('utf-8', errors='replace')!r}\n")

    def load(self, model_file):
        """
        读 save 写的 .model
        """
        self.merges = {}
        with open(model_file, encoding="utf-8") as f:
            if f.readline().strip() != "lexis bpe v1":
                raise ValueError(f"{model_file} 不是 lexis bpe v1 格式")
            for line in f:
                p0, p1 = map(int, line.split())
                self.merges[(p0, p1)] = 256 + len(self.merges)
        self.vocab = {i: bytes([i]) for i in range(256)}
        for (p0, p1), idx in self.merges.items():
            self.vocab[idx] = self.vocab[p0] + self.vocab[p1]


class RegexTokenizer(BasicTokenizer):
    def __init__(self,pattern=CJK_SPLIT_PATTERN):
        super().__init__()
        self.pattern = pattern 
        self.compiled_pattern = re.compile(pattern)

    def train(self,text,vocab_size,verbose=False):
        text_block = self.compiled_pattern.findall(text)
        ids = []
        for chunk in text_block:
            ids.append(list(chunk.encode("utf-8")))
        self.merges = {}
        self.vocab = {i:bytes([i]) for i in range(256)}
        for i in range(vocab_size-256):
            stats = {}
            for chunk in ids:
                stats = get_stats(chunk,stats)
            if stats == {}:
                break
            pair = max(stats,key=stats.get)
            idx = 256 + i
            if verbose:
                print(f"merging {pair} into new token {idx}")
            ids = [merge(chunk,pair,idx) for chunk in ids]
            self.merges[pair] = idx
            self.vocab[idx] = self.vocab[pair[0]] + self.vocab[pair[1]]

    def encode(self,text):
        ids = []
        for chunk in self.compiled_pattern.findall(text):
            ids.extend(super().encode(chunk))
        return ids

        