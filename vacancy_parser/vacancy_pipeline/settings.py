"""
Settings module — loads configuration from config.yml (paths, models, parser,
pipeline options) and secrets from .env (API keys).

Lookup order for config.yml:
  1. CONFIG_FILE environment variable (if set)
  2. config.yml in the project root (two levels up from this file)
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


# ---------------------------------------------------------------------------
# Sub-models that mirror config.yml sections
# ---------------------------------------------------------------------------


class PathsConfig(BaseModel):
    notices_dir: str = "notices"
    cv: str = "data/cv.txt"
    cover_letter_template: str = "data/cover_letter_template.txt"
    prompts_dir: str = "prompts"
    fit_evaluator_prompt: str = "prompts/fit_evaluator_v1.txt"
    cover_letter_prompt: str = "prompts/cover_letter_generator_v1.txt"
    vacancies_text_dir: str = "data/vacancies"
    cache: str = "output/cache.json"
    vacancies_json: str = "vacancies.json"
    cover_letters_dir: str = "output/cover_letters"
    tailored_cvs_dir: str = "output/tailored_cvs"
    applications_dir: str = "applications"
    cover_letter_edits_dir: str = "data/cover_letter_edits"
    cv_edits_dir: str = "data/cv_edits"
    submissions: str = "data/submissions.json"
    dashboard: str = "dashboard.html"


class ModelsConfig(BaseModel):
    evaluator: str = "gpt-4o-mini"
    cover_letter: str = "gpt-4o-mini"
    cv_adapter: str = "gpt-4o-mini"
    refiner: str = "gpt-4o-mini"


class ParserPatternsConfig(BaseModel):
    com_number: str = r"COM/\d{4}/\d+"
    grade: str = r"(?:AD|AST|AST/SC|FG\s?[IV]+)\s?\d{1,2}"
    deadline: str = r"\d{2}/\d{2}/\d{4}"
    department: str = r"(?:Directorate[‑\-]General|DG|Agency)\s+[\w\s\-–]+"


class ParserConfig(BaseModel):
    patterns: ParserPatternsConfig = Field(default_factory=ParserPatternsConfig)
    min_text_length: int = 200
    max_pages: Optional[int] = None


class PipelineConfig(BaseModel):
    max_retries: int = 3
    timeout: int = 60
    log_level: str = "INFO"
    use_cache: bool = True


class CoverLetterConfig(BaseModel):
    force_regenerate: bool = False


class CVAdapterConfig(BaseModel):
    profile_summary_sentences: int = 5
    fallback_top_skills: int = 3
    reframe_for_gaps: bool = True


class PdfConfig(BaseModel):
    engine: str = "xelatex"
    document_class: str = "letter"
    main_font: str = "Avenir"
    font_size: str = "11pt"
    geometry: str = "left=2.2cm,right=2.2cm,top=2.2cm,bottom=2.2cm"
    line_stretch: float = 1.2
    color_links: bool = False
    lang: str = "en-US"


class ServerConfig(BaseModel):
    host: str = "127.0.0.1"
    port: int = 8000


# ---------------------------------------------------------------------------
# Main Settings class
# ---------------------------------------------------------------------------


def _find_config_yml() -> Path:
    """Resolve config.yml path from env var or default location."""
    import os

    env_path = os.environ.get("CONFIG_FILE")
    if env_path:
        return Path(env_path)
    # Default: project root (two levels up from this file)
    return Path(__file__).resolve().parents[2] / "config.yml"


def _load_yaml(path: Path) -> Dict:
    """Load YAML file, returning empty dict if missing."""
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


class Settings(BaseSettings):
    """
    Unified settings loaded from config.yml + .env.

    - Secrets (openai_api_key) come from .env or environment variables.
    - All other configuration comes from config.yml with sensible defaults.
    - Environment variables still override any setting (upper-cased, e.g.
      OPENAI_API_KEY, LOG_LEVEL).
    """

    # Secrets — loaded from .env / environment
    openai_api_key: str = ""

    # Structured config sections — loaded from config.yml
    paths: PathsConfig = Field(default_factory=PathsConfig)
    models: ModelsConfig = Field(default_factory=ModelsConfig)
    parser: ParserConfig = Field(default_factory=ParserConfig)
    pipeline: PipelineConfig = Field(default_factory=PipelineConfig)
    cover_letter: CoverLetterConfig = Field(default_factory=CoverLetterConfig)
    cv_adapter: CVAdapterConfig = Field(default_factory=CVAdapterConfig)
    pdf: PdfConfig = Field(default_factory=PdfConfig)
    server: ServerConfig = Field(default_factory=ServerConfig)

    # --- Convenience aliases (backward compat) ---

    @property
    def openai_model(self) -> str:
        return self.models.evaluator

    @property
    def cover_letter_model(self) -> str:
        return self.models.cover_letter

    @property
    def max_retries(self) -> int:
        return self.pipeline.max_retries

    @property
    def log_level(self) -> str:
        return self.pipeline.log_level

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }

    def __init__(self, **kwargs):
        # Load config.yml and merge with any explicit kwargs
        yaml_data = _load_yaml(_find_config_yml())

        # Map yaml sections into kwargs if not already provided
        for section in (
            "paths",
            "models",
            "parser",
            "pipeline",
            "cover_letter",
            "cv_adapter",
            "pdf",
            "server",
        ):
            if section not in kwargs and section in yaml_data:
                kwargs[section] = yaml_data[section]

        super().__init__(**kwargs)

    def resolve_path(self, relative: str) -> Path:
        """Resolve a relative path from config against the project root."""
        root = Path(__file__).resolve().parents[2]
        return root / relative
