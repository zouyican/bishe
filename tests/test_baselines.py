from decimal import Decimal

from vme.baselines import image_free_audit,numeric_value
from vme.exploration import create_exploration


def test_numeric_rules_do_not_guess_expressions_or_units():
    assert numeric_value(" −2.5 ") == Decimal("-2.5")
    assert numeric_value("1/2") is None
    assert numeric_value("50%") is None
    assert numeric_value("3 cm") is None
    assert numeric_value("A. 3") is None
    assert numeric_value("nan") is None


def test_baselines_expose_known_option_shortcut_and_duplicates(tmp_path):
    path=create_exploration(tmp_path/"data")
    result=image_free_audit(path,tmp_path/"audit")
    row=next(r for r in result["rules"] if r["topic"]=="all" and r["rule"]=="numeric_rank_2_ascending")
    assert row["eligible"]==24 and row["correct"]==22
    assert ["explore-solid_geometry-02","explore-solid_geometry-06"] in result["duplicate_blank_input_groups"]
    assert not result["exact_duplicate_input_groups"]
    assert not any(r["uniform_image"] for r in result["image_checks"])
    assert (tmp_path/"audit/baseline-report.html").exists()
