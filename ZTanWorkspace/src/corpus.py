if __package__ and "." in __package__:
    from ..ztan import paths
else:
    from ztan import paths
from pathlib import Path

class Corpus:
    def __init__(self, folder_path = paths.DATA / "clean"):
        self.folder_path: Path = folder_path
        self.texts: dict[str, str] = {}
        self.vocab: dict[str, int] = {}
        self.tops: list[tuple[str, int]] = []

        for path in self.folder_path.glob("*.txt"):
            with open(path) as book:
                self.texts[path.stem] = book.read()
        for text in self.texts.values():
            for char in text:
                self.vocab[char] = self.vocab.get(char, 0) + 1
        for k, v in self.vocab.items():
            self.tops.append((k, v))
        self.tops.sort(key=lambda x: (-x[1], x[0]))

    def get(self, title: str) -> str:
        return self.texts[title]

    def size(self) -> int:
        return sum(len(text) for text in self.texts.values())

    def vocab_size(self):
        return len(self.vocab)

    def top(self, n) -> list[tuple[str, int]]:
        return self.tops[:n]




if __name__ == "__main__":
    corpus = Corpus(paths.DATA / "clean")
    # print(corpus.get("麦克白"))
    # print(corpus.size())
    # print(corpus.vocab_size())
    # print(corpus.top(10))
