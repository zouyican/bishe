import pytest

from vme.comparison import compare_runs
from vme.fixtures import create_demo
from vme.planning import make_plan
from vme.runner import run
from vme.storage import write_json


def make_runs(tmp_path):
    data=create_demo(tmp_path/"data")
    first_cfg=tmp_path/"first.json"
    second_cfg=tmp_path/"second.json"
    write_json(first_cfg,{"provider":"mock","model":"mock-a","temperature":0})
    write_json(second_cfg,{"provider":"mock","model":"mock-b","temperature":0,"mock_mode":"content_fixed"})
    first,second=tmp_path/"first",tmp_path/"second"
    m=make_plan(data,first_cfg,first,limit=2,size=256,permutations=1,
                conditions=("original","blank","shuffled"))
    make_plan(data,second_cfg,second,limit=2,size=256,permutations=1,
              conditions=("original","blank","shuffled"))
    return data,first,second,second_cfg,m


def test_pending_model_is_not_zero_accuracy_and_exclusions_are_separate(tmp_path):
    data,first,second,cfg,m=make_runs(tmp_path)
    run(first,tmp_path,progress=lambda _:None)
    policy=tmp_path/"errata.json"
    write_json(policy,{"dataset":"synthetic_demo","entries":[{
        "item_id":m["selected_ids"][0],"action":"exclude_in_diagnostic_view",
        "issue_url":"https://example.com/issue","reason":"test documented issue"}]})
    result=compare_runs([first,second],tmp_path/"comparison",policy)
    official=next(r for r in result["accuracy"] if r["run"]=="first" and r["view"]=="official"
                  and r["variant"]=="original" and r["dimension"]=="all")
    diagnostic=next(r for r in result["accuracy"] if r["run"]=="first" and r["view"]=="documented_exclusions"
                    and r["variant"]=="original" and r["dimension"]=="all")
    pending=next(r for r in result["accuracy"] if r["run"]=="second" and r["view"]=="official"
                 and r["variant"]=="original" and r["dimension"]=="all")
    assert official["planned"]==2 and official["completed"]==2
    assert diagnostic["planned"]==1 and diagnostic["completed"]==1
    assert pending["completed"]==0 and pending["accuracy"] is None
    assert (tmp_path/"comparison/comparison.html").is_file()
    assert not (second/"results.jsonl").exists()


def test_input_mismatch_refuses_unfair_comparison(tmp_path):
    data,first,second,cfg,m=make_runs(tmp_path)
    different=tmp_path/"different"
    make_plan(data,cfg,different,limit=2,size=512,permutations=1,
              conditions=("original","blank","shuffled"))
    with pytest.raises(ValueError,match="inputs differ"):
        compare_runs([first,different],tmp_path/"compare")


def test_different_decoding_protocol_requires_new_comparison(tmp_path):
    data,first,second,cfg,m=make_runs(tmp_path)
    write_json(cfg,{"provider":"mock","model":"mock-b","temperature":1})
    other=tmp_path/"other"
    make_plan(data,cfg,other,limit=2,size=256,permutations=1,
              conditions=("original","blank","shuffled"))
    with pytest.raises(ValueError,match="protocol differs"):
        compare_runs([first,other],tmp_path/"compare")


def test_successful_but_truncated_output_is_reported_separately(tmp_path):
    from vme.planning import verify_plan
    from vme.storage import append_jsonl
    data,first,second,cfg,m=make_runs(tmp_path)
    manifest,trials=verify_plan(first)
    t=next(t for t in trials if t["condition"]=="blank")
    append_jsonl(first/"results.jsonl",{"trial_id":t["trial_id"],"plan_id":manifest["plan_id"],
        "status":"ok","correct":False,"predicted_index":None,"predicted_content":None,
        "parse_mode":"truncated","finish_reason":"length"})
    result=compare_runs([first,second],tmp_path/"comparison")
    row=next(r for r in result["accuracy"] if r["run"]=="first" and r["view"]=="official"
             and r["dimension"]=="all" and r["variant"]=="blank")
    assert row["completed"]==1 and row["correct"]==0 and row["accuracy"]==0
    assert row["invalid_answers"]==1 and row["truncated_answers"]==1
    assert row["api_errors"]==0 and row["pending"]==1


def test_shared_item_exclusion_allows_comparison_of_different_run_manifests(tmp_path):
    data,first,second,cfg,m=make_runs(tmp_path)
    excluded=m["selected_ids"][0]
    import shutil
    subset_dir=tmp_path/"subset-data"
    shutil.copytree(data.parent,subset_dir)
    subset=subset_dir/"items.jsonl"
    selected=set(m["selected_ids"])-{excluded}
    source=data.read_text(encoding="utf-8").splitlines()
    subset.write_text("\n".join(line for line in source if __import__('json').loads(line)["id"] in selected)+"\n",encoding="utf-8")
    third=tmp_path/"third"
    make_plan(subset,cfg,third,limit=1,size=256,permutations=1,
              conditions=("original","blank","shuffled"))
    result=compare_runs([first,third],tmp_path/"shared-compare",exclude_item_ids={excluded})
    assert result["run_excluded_item_ids"]==[excluded]
    rows=[r for r in result["accuracy"] if r["dimension"]=="all" and r["view"]=="shared_items"]
    assert all(r["planned"]==1 for r in rows)


def test_shared_item_exclusion_still_checks_remaining_inputs(tmp_path):
    data,first,second,cfg,m=make_runs(tmp_path)
    different=tmp_path/"different"
    make_plan(data,cfg,different,limit=2,seed=99,size=256,permutations=1,
              conditions=("original","blank","shuffled"))
    with pytest.raises(ValueError,match="inputs differ"):
        compare_runs([first,different],tmp_path/"compare",exclude_item_ids={m["selected_ids"][0]})
