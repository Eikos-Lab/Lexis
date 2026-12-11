import json

from corpus import Corpus
from bpe import BPE

from pathlib import Path
from ztan import paths
import time

class CharacterTokenizer:
    def __init__(self, encoder: dict[str, int]) -> None:
        self.encoder: dict[str, int] = encoder.copy()
        self.decoder: dict[int, str] = {}
        for k, v in self.encoder.items():
            self.decoder[v] = k

    @classmethod
    def from_json(cls, load_path: str | Path = paths.DATA / "tokenized/char/char.json"):
        with open(load_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        return cls(data["encoder"])

    @classmethod
    def from_corpus(cls, corpus: Corpus):
        encoder: dict[str, int] = {}
        for i, (char, freq) in enumerate(corpus.tops):
            encoder[char] = i
        return cls(encoder)

    def encode(self, text: str) -> list[int]:
        return [self.encoder[c] for c in text]

    def decode(self, tokens: list[int]) -> str:
        return "".join(self.decoder[t] for t in tokens)

    def save(self, save_path: str | Path = paths.DATA / "tokenized/char/char.json") -> None:
        save_path = Path(save_path)
        save_path.parent.mkdir(exist_ok=True, parents=True)
        data = {
            "encoder": self.encoder
        }
        with open(save_path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=4)


class BPETokenizer:
    def __init__(
            self,
            char_tokenizer: CharacterTokenizer,
            merges: dict[tuple[int, int], int]
    ) -> None:
        self.char_tokenizer = char_tokenizer
        self.merges = merges.copy()

    def encode(self, text: str) -> list[int]:
        return BPE.encode(self.char_tokenizer.encode(text), self.merges)

    def decode(self, tokens: list[int]) -> str:
        return self.char_tokenizer.decode(BPE.decode(tokens, self.merges))

    def vocab_size(self) -> int:
        return len(self.char_tokenizer.encoder) + len(self.merges)

    @classmethod
    def from_corpus(
            cls,
            corpus: Corpus,
            target_vocab_size: int
    ):
        character_tokenizer = CharacterTokenizer.from_corpus(corpus)
        documents = [
            character_tokenizer.encode(text)
            for text in corpus.texts.values()
        ]
        merges = BPE.train(
            documents,
            len(character_tokenizer.encoder),
            target_vocab_size
        )
        return cls(character_tokenizer, merges)


if __name__ == "__main__":
    corpus = Corpus(paths.DATA / "clean")

    start = time.perf_counter()

    tokenizer = BPETokenizer.from_corpus(corpus, 4359)

    elapsed = time.perf_counter() - start


    print(f"Training time: {elapsed:.3f} s")
    print(f"Vocabulary size: {tokenizer.vocab_size()}")