import json
from pathlib import Path

import pytest
from PIL import Image

from vme.fixtures import create_demo
from vme.images import normalized_image, shuffle_blocks
from vme.importers import import_mathvista
from vme.models import ModelError, OpenAICompatible, parse_answer
from vme.planning import make_plan, verify_plan
from vme.reporting import report
from vme.review import export_review, prepare_review
from vme.runner import run
from vme.schema import load_dataset
from vme.storage import append_jsonl, read_json, read_jsonl, write_json


@pytest.fixture
def demo(tmp_path):
    return create_demo(tmp_path/"data")


@pytest.fixture
def mock(tmp_path):
    path = tmp_path/"mock.json"
    write_json(path, {"provider":"mock", "model":"mock", "mock_mode":"position_a"})
    return path


def plan(tmp_path, demo, mock, **kwargs):
    out = tmp_path/"run"
    make_plan(demo, mock, out, limit=2, size=256, **kwargs)
    return out


@pytest.mark.parametrize("text,n,expected", [
    ('{"answer":"B"}',4,1), ('```json\n{"answer":"C"}\n```',4,2),
    ('a',4,0), ('The answer is A or B',4,None), ('{"answer":"Z"}',4,None),
    ('{"answer":0}',4,None), ('{"answer":"AB"}',4,None), ('["A"]',4,None),
    ('{"answer":"A"}\n{"answer":"B"}',4,None), ('',4,None)])
def test_answer_parser_does_not_guess_letters(text,n,expected):
    assert parse_answer(text,n)[0] == expected


def test_exact_references_and_changed_diagrams(demo):
    items = load_dataset(demo)
    assert len(items) == 8
    for item in items:
        cf = item["counterfactual"]
        old = item["choices"][item["answer"]]
        new = item["choices"][cf["answer"]]
        assert old != new
        assert (demo.parent/item["image"]).read_bytes() != (demo.parent/cf["image"]).read_bytes()
        ev = cf["verification"]["evidence"]
        if item["topic"] == "function":
            assert int(new) == ev["slope"]*ev["x"]+ev["intercept"]
        else:
            assert int(new)**2 == ev["leg_a"]**2+ev["leg_b"]**2


def test_same_pixels_under_shuffle_and_seed():
    im = Image.new("RGB",(16,16))
    im.putdata([(i,255-i,13) for i in range(256)])
    result = shuffle_blocks(im,4,42)
    assert sorted(im.getdata()) == sorted(result.getdata())
    assert im.tobytes() != result.tobytes()
    assert result.tobytes() == shuffle_blocks(im,4,42).tobytes()


def test_transparent_input_on_white(tmp_path):
    p = tmp_path/"a.png"
    Image.new("RGBA",(20,20),(0,0,0,0)).save(p)
    im = normalized_image(p,128)
    assert set(im.getdata()) == {(255,255,255)}


def test_plan_mapping_and_reproducibility(tmp_path,demo,mock):
    out = plan(tmp_path,demo,mock)
    manifest,trials = verify_plan(out)
    other=tmp_path/"other"
    manifest2=make_plan(demo,mock,other,limit=2,size=256)
    assert manifest["plan_id"] == manifest2["plan_id"]
    assert len(trials)==14
    for t in trials:
        assert t["choices"][t["correct_index"]] == t["correct_content"]
        if t["permutation"]:
            assert t["option_order"] != list(range(4))
    for uid in manifest["selected_ids"]:
        orders=[t["option_order"] for t in trials if t["item_id"]==uid and t["permutation"]]
        assert len({tuple(o) for o in orders})==3
    blank=next(t for t in trials if t["condition"]=="blank")
    with Image.open(out/blank["image"]) as im:
        assert im.size == (256,256)
        assert set(im.getdata()) == {(255,255,255)}


def test_plan_can_skip_only_conditions_already_completed_for_specific_items(tmp_path,demo,mock):
    items=load_dataset(demo)
    skipped_item=items[0]["id"]
    out=tmp_path/"skip-conditions"
    manifest=make_plan(demo,mock,out,limit=len(items),size=256,permutations=0,
                       conditions=("original","no_image","blank","shuffled"),
                       skip_conditions_by_item={skipped_item:{"original","blank","shuffled"}})
    _,trials=verify_plan(out)
    item_trials=[t for t in trials if t["item_id"]==skipped_item]
    assert manifest["n_trials"]==len(items)*4-3
    assert [t["condition"] for t in item_trials]==["no_image"]
    with pytest.raises(ValueError,match="All requested conditions"):
        make_plan(demo,mock,tmp_path/"skip-all",limit=len(items),size=256,permutations=0,
                  conditions=("original","no_image"),
                  skip_conditions_by_item={skipped_item:{"original","no_image","blank"}})


def test_resume_does_not_repeat_successful_calls(tmp_path,demo,mock):
    out=plan(tmp_path,demo,mock)
    first=run(out,tmp_path,max_new_calls=3,progress=lambda _:None)
    assert first["new_calls"]==3
    second=run(out,tmp_path,progress=lambda _:None)
    assert second["new_calls"]==11
    third=run(out,tmp_path,progress=lambda _:None)
    assert third["new_calls"]==0
    assert len(read_jsonl(out/"results.jsonl"))==14
    result=report(out)
    assert result["completed_trials"]==14
    assert result["mock"] is True
    assert (out/"reports/report.html").is_file()


@pytest.mark.parametrize("filename",["model.json","trials.jsonl","image"])
def test_modified_artifacts_cannot_resume(tmp_path,demo,mock,filename):
    out=plan(tmp_path,demo,mock)
    if filename=="image":
        _,trials=verify_plan(out)
        p=out/trials[0]["image"]
        p.write_bytes(p.read_bytes()+b"tampered")
    else:
        p=out/filename
        p.write_bytes(p.read_bytes()+b" ")
        if filename=="model.json":
            cfg=read_json(p);cfg["model"]="changed";write_json(p,cfg)
    with pytest.raises(ValueError,match="changed"):
        verify_plan(out)


def real_config(path,max_cny=1,reserve=.6):
    write_json(path,{"provider":"openai_compatible","model":"test-vision",
        "base_url":"https://example.com/v1","api_key_env":"TEST_VISION_KEY",
        "request_interval_seconds":0,
        "budget":{"max_cny":max_cny,"reserve_per_call_cny":reserve,"prices_checked_by_user":True}})


def test_budget_and_api_credential_guard(tmp_path,demo,monkeypatch):
    cfg=tmp_path/"real.json";real_config(cfg)
    out=tmp_path/"run";make_plan(demo,cfg,out,limit=1,size=256)
    with pytest.raises(ValueError,match="execute"):
        run(out,tmp_path)
    monkeypatch.setenv("TEST_VISION_KEY","secret-not-logged")
    class Fake:
        def predict(self,**kwargs):
            assert "answer" not in kwargs
            assert "correct_index" not in kwargs
            return {"text":'{"answer":"A"}',"usage":{},"finish_reason":"stop"}
    monkeypatch.setattr("vme.runner.get_model",lambda _:Fake())
    status=run(out,tmp_path,execute=True,progress=lambda _:None)
    assert status["new_calls"]==1
    assert status["stop_reason"]=="budget_limit"
    assert status["project_reserved_cny"]==.6
    second=run(out,tmp_path,execute=True,progress=lambda _:None)
    assert second["new_calls"]==0
    assert "secret-not-logged" not in (out/"results.jsonl").read_text()


def test_project_budget_cap_can_be_set_for_a_user_authorized_full_run(tmp_path,demo,monkeypatch):
    cfg=tmp_path/"real.json";real_config(cfg,max_cny=5,reserve=.6)
    config=read_json(cfg);config["budget"]["project_max_cny"]=120;write_json(cfg,config)
    out=tmp_path/"run";make_plan(demo,cfg,out,limit=1,size=256,permutations=0,conditions=("original",))
    monkeypatch.setenv("TEST_VISION_KEY","secret")
    class Fake:
        def predict(self,**kwargs):return {"text":'{"answer":"A"}',"usage":{"total_tokens":10}}
    monkeypatch.setattr("vme.runner.get_model",lambda _:Fake())
    status=run(out,tmp_path,execute=True,progress=lambda _:None)
    assert status["new_calls"]==1 and status["stop_reason"]=="completed"
    assert status["project_reserved_cny"]==.6


def test_errors_preserve_reservation_and_require_explicit_retry(tmp_path,demo,monkeypatch):
    cfg=tmp_path/"real.json";real_config(cfg,max_cny=5,reserve=.25)
    out=tmp_path/"run";make_plan(demo,cfg,out,limit=1,size=256)
    class Failing:
        def predict(self,**kwargs):raise ModelError("API timeout")
    monkeypatch.setattr("vme.runner.get_model",lambda _:Failing())
    status=run(out,tmp_path,execute=True,progress=lambda _:None)
    assert status["new_calls"]==1 and status["stop_reason"]=="api_error"
    assert status["project_reserved_cny"]==.25
    assert len(read_jsonl(out/"results.jsonl"))==1
    # Resume continues other pending trials, not the failed one.
    status=run(out,tmp_path,execute=True,max_new_calls=1,progress=lambda _:None)
    result=read_jsonl(out/"results.jsonl")
    assert result[0]["trial_id"] != result[1]["trial_id"]
    run(out,tmp_path,execute=True,retry_errors=True,max_new_calls=1,progress=lambda _:None)
    result=read_jsonl(out/"results.jsonl")
    assert result[-1]["trial_id"]==result[0]["trial_id"] and result[-1]["attempt"]==2


def test_orphan_reservation_is_not_automatically_retried(tmp_path,demo,monkeypatch):
    cfg=tmp_path/"real.json";real_config(cfg,max_cny=5,reserve=.25)
    out=tmp_path/"run";m=make_plan(demo,cfg,out,limit=1,size=256)
    _,trials=verify_plan(out)
    append_jsonl(tmp_path/"runs/budget-ledger.jsonl",{"plan_id":m["plan_id"],"trial_id":trials[0]["trial_id"],"reserved_cny":.25})
    class Fake:
        def predict(self,**kwargs):return {"text":'{"answer":"A"}',"usage":{}}
    monkeypatch.setattr("vme.runner.get_model",lambda _:Fake())
    run(out,tmp_path,execute=True,max_new_calls=1,progress=lambda _:None)
    rows=read_jsonl(out/"results.jsonl")
    assert rows[0]["trial_id"]==trials[1]["trial_id"]


def test_client_payload_never_contains_reference_answer(tmp_path,monkeypatch):
    monkeypatch.setenv("TEST_VISION_KEY","secret")
    client=OpenAICompatible({"api_key_env":"TEST_VISION_KEY","base_url":"https://example.com/v1",
                            "model":"vision","temperature":0,"max_tokens":128})
    im=tmp_path/"i.png";Image.new("RGB",(32,32),"white").save(im)
    class Response:
        status_code=200
        def json(self):return {"choices":[{"message":{"content":'{"answer":"B"}'},"finish_reason":"stop"}],
                               "model":"vision-version","usage":{"prompt_tokens":5,"completion_tokens":4}}
    def post(url,**kwargs):
        assert url=="https://example.com/v1/chat/completions"
        assert kwargs["allow_redirects"] is False
        payload=kwargs["json"]
        assert set(payload)=={"model","temperature","max_tokens","messages"}
        assert payload["messages"][1]["content"][0]["image_url"]["url"].startswith("data:image/png;base64,")
        return Response()
    monkeypatch.setattr(client.session,"post",post)
    assert client.predict(system="system",prompt="question",image=im,choices=["3","4"])["resolved_model"]=="vision-version"


def test_no_image_condition_sends_text_without_image_and_exports_report(tmp_path,demo,mock,monkeypatch):
    out=tmp_path/"no-image-run"
    manifest=make_plan(demo,mock,out,limit=1,permutations=0,
                       conditions=("original","no_image","blank","shuffled"),size=256)
    _,trials=verify_plan(out)
    no_image=next(t for t in trials if t["condition"]=="no_image")
    assert manifest["n_trials"]==4
    assert no_image["image"] is None and no_image["image_sha256"] is None

    monkeypatch.setenv("TEST_VISION_KEY","secret")
    client=OpenAICompatible({"api_key_env":"TEST_VISION_KEY","base_url":"https://example.com/v1",
                            "model":"vision","temperature":0,"max_tokens":128})
    class Response:
        status_code=200
        def json(self):return {"choices":[{"message":{"content":'{"answer":"A"}'},"finish_reason":"stop"}],"usage":{}}
    def post(url,**kwargs):
        payload=kwargs["json"]
        assert payload["messages"][1]["content"]==[{"type":"text","text":"prompt"}]
        return Response()
    monkeypatch.setattr(client.session,"post",post)
    assert client.predict(system="system",prompt="prompt",image=None,choices=["3","4"])["text"]=='{"answer":"A"}'

    seen_images=[]
    class Fake:
        def predict(self,**kwargs):
            seen_images.append(kwargs["image"])
            return {"text":'{"answer":"A"}',"usage":{}}
    monkeypatch.setattr("vme.runner.get_model",lambda _:Fake())
    run(out,tmp_path,progress=lambda _:None)
    assert seen_images.count(None)==1
    summary=report(out)
    assert summary["planned_trials"]==4 and summary["completed_trials"]==4
    html=(out/"reports/report.html").read_text(encoding="utf-8")
    assert "无图（仅文字）" in html and "本条件仅发送题干和选项" in html


def test_paired_metrics_use_common_items_and_new_answers(tmp_path,demo,mock):
    out=plan(tmp_path,demo,mock,permutations=0)
    _,trials=verify_plan(out)
    # Original: both correct; blank: one correct, one API failure;
    # counterfactual: always repeats old content, so new-answer accuracy is zero.
    for t in trials:
        if t["condition"]=="shuffled":continue
        error=t["condition"]=="blank" and t["item_id"]==trials[0]["item_id"]
        pred=t["choices"].index(t["old_correct_content"]) if t["condition"]=="counterfactual" else t["correct_index"]
        append_jsonl(out/"results.jsonl",{"trial_id":t["trial_id"],"status":"error" if error else "ok",
            "predicted_index":pred,"predicted_content":t["choices"][pred],"correct":False if error else pred==t["correct_index"]})
    s=report(out)
    assert s["old_answer_rate"]==1
    assert s["original_correct_cf_pairs"]==2
    import csv
    with (out/"reports/paired.csv").open(encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))
    cf=next(r for r in rows if r["dimension"]=="all" and r["condition"]=="counterfactual")
    assert float(cf["drop_pp"])==100
    assert cf["completed_pairs"]=="2"
    shuffled=next(r for r in rows if r["dimension"]=="all" and r["condition"]=="shuffled")
    assert shuffled["completed_pairs"]=="0" and shuffled["drop_pp"]==""


def test_partial_jsonl_tail_can_resume_without_losing_complete_lines(tmp_path):
    p=tmp_path/"r.jsonl"
    p.write_bytes(b'{"a":1}\n{"a":')
    assert read_jsonl(p,repair_tail=True)==[{"a":1}]
    append_jsonl(p,{"a":2})
    assert read_jsonl(p)==[{"a":1},{"a":2}]


def test_local_mathvista_import_does_not_assume_letter_answers(tmp_path):
    images=tmp_path/"raw";images.mkdir()
    Image.new("RGB",(30,30),"white").save(images/"one.png")
    metadata=tmp_path/"testmini.json"
    write_json(metadata,{"1":{"question":"Find a number","question_type":"multi_choice","image":"one.png",
                             "choices":["3","5","7"],"answer":"5","metadata":{"category":"geometry"}},
                         "2":{"question_type":"free_form","choices":None}})
    target=import_mathvista(metadata,images,tmp_path/"import",limit=20)
    items=load_dataset(target)
    assert len(items)==1 and items[0]["answer"]==1 and items[0]["difficulty"]=="unknown"
    assert items[0]["image_required"] is None


def test_independent_review_does_not_promote_reference(tmp_path,demo,mock):
    out=tmp_path/"review"
    m=prepare_review(demo,mock,out,limit=1)
    assert m["purpose"]=="independent_answer_review"
    verify_plan(out)
    run(out,tmp_path,progress=lambda _:None)
    rows=export_review(out)
    assert len(rows)==2
    assert all(r["decision"]=="mock_only" for r in rows)
    assert load_dataset(demo)[0]["counterfactual"]["verification"]["method"]=="exact_fraction_evaluation"

