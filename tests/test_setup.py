"""Smoke tests for the M0 repository scaffold and configuration utilities."""

from __future__ import annotations

import importlib
import random
from pathlib import Path

import pytest

import clinextract
from clinextract.config import load_config, set_seed

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_package_version() -> None:
    assert isinstance(clinextract.__version__, str)
    assert clinextract.__version__ == "0.1.0"


@pytest.mark.parametrize(
    "subpackage",
    ["data", "models", "grounding", "assertion", "fhir", "eval", "api", "demo"],
)
def test_subpackages_importable(subpackage: str) -> None:
    module = importlib.import_module(f"clinextract.{subpackage}")
    assert module is not None


def test_load_base_config() -> None:
    cfg = load_config(REPO_ROOT / "configs" / "base.yaml")
    assert cfg["project"]["name"] == "clinextract"
    assert cfg["project"]["seed"] == 42
    assert cfg["huggingface"]["org"] == "aafreenri6"
    assert cfg["huggingface"]["private"] is True
    assert cfg["entity_types"] == [
        "CONDITION",
        "MEDICATION",
        "DOSAGE",
        "SIGN_SYMPTOM",
        "PROCEDURE",
        "DATE_OR_DURATION",
    ]


def test_load_config_errors(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "missing.yaml")

    bad_yaml = tmp_path / "list.yaml"
    bad_yaml.write_text("- a\n- b\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Expected mapping"):
        load_config(bad_yaml)


def test_set_seed_deterministic() -> None:
    set_seed(123)
    first = [random.random() for _ in range(5)]
    set_seed(123)
    second = [random.random() for _ in range(5)]
    assert first == second


@pytest.mark.parametrize(
    "doc_name",
    ["BRIEF.md", "DECISIONS.md", "DATASETS.md", "ERROR_ANALYSIS.md", "MODEL_CARD.md"],
)
def test_required_docs_exist(doc_name: str) -> None:
    doc_path = REPO_ROOT / "docs" / doc_name
    assert doc_path.is_file()
    assert doc_path.stat().st_size > 0
