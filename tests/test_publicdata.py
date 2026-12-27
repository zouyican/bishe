import pytest

from vme.publicdata import select_public_items, STRATA


def metadata_fixture():
    data={}
    for source,n in STRATA.items():
        for i in range(n+3):
            pid=f"{source}-{i}"
            data[pid]={"pid":pid,"question_type":"multi_choice","choices":["1","2"],
                       "metadata":{"source":source,"split":"testmini",
                                   "context":"function plot" if source=="FunctionQA" else "geometry diagram"}}
    return data


def test_stratified_selection_uses_metadata_not_model_answers():
    data=metadata_fixture()
    rows=select_public_items(data)
    from collections import Counter
    assert Counter(r["metadata"]["source"] for r in rows)==STRATA
    assert [r["pid"] for r in rows]==[r["pid"] for r in select_public_items(dict(reversed(list(data.items()))))]
    assert [r["pid"] for r in rows]!=[r["pid"] for r in select_public_items(data,seed=2028)]


def test_missing_stratum_refuses_silent_substitution():
    with pytest.raises(ValueError,match="Not enough"):
        select_public_items({})
