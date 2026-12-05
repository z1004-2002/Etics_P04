import json
from pathlib import Path

import pytest

from etics.application.dto import ChatMessage
from etics.application.errors import ConfigurationError
from etics.infrastructure.extraction.file_inventory import FileSystemInventory
from etics.infrastructure.llm.stub_client import StubLLMClient
from etics.infrastructure.quality_config import load_quality_config

ROOT = Path(__file__).resolve().parents[3]


def test_inventory_lists_supported_files_recursively_sorted_and_ignores_hidden(
    tmp_path: Path,
) -> None:
    for relative in ("b/z.pdf", "a/y.DOCX", "a/x.txt", "a/.gitkeep", "a/notes.md", ".h/w.pdf"):
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"x")

    found = FileSystemInventory().list_documents(tmp_path)
    names = [p.relative_to(tmp_path).as_posix() for p in found]

    assert names == ["a/x.txt", "a/y.DOCX", "b/z.pdf"]


def test_shipped_quality_config_is_valid_and_has_no_invented_legal_rule() -> None:
    config = load_quality_config(ROOT / "config" / "quality.yaml")

    assert "employer_name" in config.tracked_fields
    assert all(fields == () for fields in config.mandatory_mentions.values())


def write_config(tmp_path: Path, content: str) -> Path:
    path = tmp_path / "quality.yaml"
    path.write_text(content, encoding="utf-8")
    return path


def test_quality_config_reads_mandatory_mentions_per_contract_type(tmp_path: Path) -> None:
    path = write_config(
        tmp_path, "tracked_fields: [job_title]\nmandatory_mentions:\n  CDD: [end_date]\n"
    )

    config = load_quality_config(path)

    assert config.tracked_fields == ("job_title",)
    assert list(config.mandatory_mentions.values()) == [("end_date",)]


@pytest.mark.parametrize(
    "content",
    [
        "tracked_fields: [champ_inconnu]\n",
        "mandatory_mentions:\n  CDD: [champ_inconnu]\n",
        "mandatory_mentions:\n  INTERIM: []\n",
        "tracked_fields: [: pas du yaml",
    ],
)
def test_invalid_quality_config_is_rejected_with_a_message(tmp_path: Path, content: str) -> None:
    with pytest.raises(ConfigurationError):
        load_quality_config(write_config(tmp_path, content))


def test_stub_llm_groups_paragraphs_by_article_and_returns_no_field() -> None:
    body = "\n".join(
        ["[P1] CONTRAT", "[P2] Article 1 - A", "[P3] texte", "[P4] Article 2 - B", "[P5] suite"]
    )

    response = StubLLMClient().generate_structured([ChatMessage("user", body)], {})

    assert [c["paragraph_ids"] for c in response["clauses"]] == [["P1"], ["P2", "P3"], ["P4", "P5"]]
    assert response["fields"] == {}
    json.dumps(response)
