import json

from corpus import Corpus
from pathlib import Path
from ztan import paths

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

if __name__ == "__main__":
    from ztan import paths

    corpus = Corpus(paths.DATA / "clean")
    text = "".join(corpus.texts.values())

    tokenizer = CharacterTokenizer.from_corpus(corpus)

    tokens: list[int] = tokenizer.encode(text)

    print(len(tokens))

    tokenizer.save()

    tokenizer = CharacterTokenizer.from_json(paths.DATA / "tokenized/char/char.json")

    tokens = tokenizer.encode(text)
    print(len(tokens))


    assert tokenizer.decode(tokens) == text