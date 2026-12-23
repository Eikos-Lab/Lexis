import re
import heapq
import collections
from bpe import get_stats,merge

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
            pair = min(stats, key=lambda p: (-stats[p], p))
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
        counter = collections.Counter(text_block)
        words = []
        freqs = []
        for chunk, n in counter.items():
            words.append(list(chunk.encode("utf-8")))
            freqs.append(n)
        stats = {}
        where = {}
        for w in range(len(words)):
            f = freqs[w]
            for p,n in get_stats(words[w]).items():
                stats[p] = stats.get(p,0) + n*f
                if p not in where:
                    where[p] = set()
                where[p].add(w)
        h = []
        for p,c in stats.items():
            h.append((-c,p))
        heapq.heapify(h)
        self.merges = {}
        self.vocab = {i:bytes([i]) for i in range(256)}

        for i in range(vocab_size-256):
            if stats == {}:
                break
            while True:
                c,p = heapq.heappop(h)
                if stats.get(p) == -c:
                    pair = p
                    break
            idx = 256 + i
            if verbose:
                print(f"merging {pair} into new token {idx}")
            self.merges[pair] = idx
            self.vocab[idx] = self.vocab[pair[0]] + self.vocab[pair[1]]
            changed = set()
            for w in where.pop(pair):
                old = words[w]
                f = freqs[w]
                for p,n in get_stats(old).items():
                    changed.add(p)
                    stats[p] -= n*f
                    if stats[p] == 0:
                        del stats[p]
                    if p != pair:
                        where[p].discard(w)
                words[w] = merge(old,pair,idx)
                for p,n in get_stats(words[w]).items():
                    changed.add(p)
                    stats[p] = stats.get(p,0) + n*f
                    if p not in where:
                        where[p] = set()
                    where[p].add(w)
            for p in changed:
                if p in stats:
                    heapq.heappush(h,(-stats[p],p))

    def encode(self,text):
        ids = []
        for chunk in self.compiled_pattern.findall(text):
            ids.extend(super().encode(chunk))
        return ids

        