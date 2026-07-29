import re
import subprocess
import logging
from pathlib import Path
from vacancy_pipeline.ports.extractor import TextExtractor

logger = logging.getLogger(__name__)


class PdfExtractor(TextExtractor):

    def extract(self, path: Path) -> str:
        try:
            result = subprocess.run(
                ["pdftotext", "-layout", str(path), "-"],
                capture_output=True,
                text=True,
                timeout=5,
                check=True,
            )
            return self._clean(result.stdout)
        except Exception as e:
            logger.error(f"PDF extraction failed for {path.name}: {e}")
            return ""

    def _clean(self, text: str) -> str:
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"\n\s*Page\s+\d+\s*(?:of\s+\d+)?\s*\n", "\n", text, flags=re.I)
        text = re.sub(r"Electronically signed.*", "", text, flags=re.I | re.S)
        return text.strip()
