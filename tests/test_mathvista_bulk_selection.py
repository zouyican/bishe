from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_mathvista_math_targeted import select_items, write_review_template  # noqa: E402


def _row(pid, question, choices, answer, *, category="math-targeted-vqa"):
    return {
        "pid": str(pid), "question": question, "choices": choices, "answer": answer,
        "image": f"images/{pid}.jpg", "question_type": "multi_choice",
        "metadata": {"category": category, "source": "UnitTest", "context": "diagram"},
    }


def test_bulk_selection_deduplicates_without_looking_at_outputs():
    metadata = {
        "10": _row(10, "Find x.", ["2", "3"], "2"),
        "2": _row(2, " Find   x. ", ["2", "3"], "2"),
        "3": _row(3, "Other question", ["5", "6"], "6", category="general-vqa"),
    }
    selected, duplicate_groups, exclusions = select_items(metadata)
    assert [row["pid"] for row in selected] == ["2"]
    assert duplicate_groups == [{
        "question_choice_duplicate_group": ["2", "10"],
        "kept_pid": "2",
        "excluded_pids": ["10"],
        "rule": "Keep the numerically smallest PID. This rule does not use model outputs or correctness.",
    }]
    assert exclusions == []


def test_bulk_selection_excludes_ambiguous_choices_and_unmappable_answer():
    metadata = {
        "1": _row(1, "Duplicate choices", ["4", "4"], "4"),
        "2": _row(2, "Unmapped answer", ["1", "2"], "3"),
        "3": _row(3, "Valid", ["7", "8"], "7"),
    }
    selected, duplicate_groups, exclusions = select_items(metadata)
    assert [row["pid"] for row in selected] == ["3"]
    assert duplicate_groups == []
    assert [row["pid"] for row in exclusions] == ["1", "2"]
    assert exclusions[0]["reasons"] == [
        "Choice strings are not unique.",
        "Official answer does not uniquely match one choice string under the exact-content mapping rule.",
    ]
    assert exclusions[1]["reasons"] == [
        "Official answer does not uniquely match one choice string under the exact-content mapping rule.",
    ]


def test_review_template_keeps_labels_empty(tmp_path):
    dataset = tmp_path / "dataset"
    dataset.mkdir()
    (dataset / "items.jsonl").write_text(
        '{"id":"mathvista-1","provenance":{"source_metadata":{"source":"UnitTest","context":"diagram"}}}\n',
        encoding="utf-8")
    target = write_review_template(dataset)
    import csv
    with target.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 1
    assert rows[0]["item_id"] == "mathvista-1"
    assert rows[0]["source_component"] == "UnitTest"
    assert rows[0]["image_context"] == "diagram"
    assert rows[0]["image_required_judgement"] == ""
    assert rows[0]["solvable_from_text_without_image"] == ""

