from pathlib import Path


class TextExtractor:
    def extract(self, path: Path) -> str:
        raise NotImplementedError
