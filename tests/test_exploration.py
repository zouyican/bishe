from collections import Counter
from pathlib import Path

from vme.exploration import create_exploration
from vme.planning import make_plan
from vme.reporting import report
from vme.runner import run
from vme.schema import load_dataset
from vme.storage import write_json


def test_corner_intersection_keeps_visible_function_line(tmp_path):
    from PIL import Image
    from vme.fixtures import graph
    path = tmp_path/"corner.png"
    graph(path, 1, 0)
    with Image.open(path) as im:
        blue = [(x,y) for y in range(im.height) for x in range(im.width)
                if (lambda c:c[2]>c[0]*1.5 and c[2]>c[1]*1.2 and c[2]>100)(im.getpixel((x,y)))]
    assert len(blue) > 1000
    assert max(x for x,y in blue)-min(x for x,y in blue)>400
    assert max(y for x,y in blue)-min(y for x,y in blue)>200


def test_exploration_references_choices_and_coverage(tmp_path):
    path = create_exploration(tmp_path/"data")
    items = load_dataset(path)
    assert Counter(t["topic"] for t in items) == {"function":8,"plane_geometry":8,"solid_geometry":8}
    for topic in {t["topic"] for t in items}:
        assert Counter(t["answer"] for t in items if t["topic"]==topic) == {0:2,1:2,2:2,3:2}
    for t in items:
        assert len(t["choices"]) == 4
        params = t["provenance"]["parameters"]
        changed = t["counterfactual"]["verification"]["evidence"]["parameters"]
        def reference(p):
            if t["topic"]=="function":return p["slope"]*t["provenance"]["evaluation_x"]+p["intercept"]
            if t["topic"]=="solid_geometry":return p["width"]*p["depth"]*p["height"]
            # Independent geometric reference to the squared length.
            return p["a"]**2+p["b"]**2
        old,new = int(t["choices"][t["answer"]]), int(t["choices"][t["counterfactual"]["answer"]])
        assert old != new
        assert reference(params) == (old**2 if t["topic"]=="plane_geometry" else old)
        assert reference(changed) == (new**2 if t["topic"]=="plane_geometry" else new)
        assert "question" not in t["counterfactual"] and "choices" not in t["counterfactual"]


def test_complete_exploration_and_embedded_report(tmp_path):
    data = create_exploration(tmp_path/"data")
    cfg=tmp_path/"mock.json";write_json(cfg,{"provider":"mock","model":"mock-a"})
    out=tmp_path/"run"
    manifest=make_plan(data,cfg,out,limit=24,size=256)
    assert manifest["n_trials"] == 168
    status=run(out,tmp_path,progress=lambda _:None)
    assert status["n_ok"] == 168
    summary=report(out)
    assert summary["synthetic_only"] is True
    html=(out/"reports/report.html").read_text(encoding="utf-8")
    assert html.count('class="item"') == 24
    assert html.count("data:image/png;base64,") == 96
    assert "solid_geometry" in html and "168/168" in html


def test_token_guard_survives_resume(tmp_path,monkeypatch):
    data=create_exploration(tmp_path/"data")
    cfg=tmp_path/"cfg.json"
    write_json(cfg,{"provider":"openai_compatible","model":"vision","base_url":"https://example.com/v1",
        "api_key_env":"NO_REAL_KEY","request_interval_seconds":0,
        "budget":{"prices_checked_by_user":True,"max_cny":5,"reserve_per_call_cny":.25,
                  "max_recorded_tokens":1800,"reserve_per_call_tokens":1000}})
    out=tmp_path/"run";make_plan(data,cfg,out,limit=1,size=256)
    class Fake:
        def predict(self,**kwargs):
            return {"text":'{"answer":"A"}',"usage":{"total_tokens":900}}
    monkeypatch.setattr("vme.runner.get_model",lambda _:Fake())
    first=run(out,tmp_path,execute=True,progress=lambda _:None)
    assert first["new_calls"]==1 and first["stop_reason"]=="token_limit"
    second=run(out,tmp_path,execute=True,progress=lambda _:None)
    assert second["new_calls"]==0 and second["recorded_tokens"]==900


def test_usage_missing_stops_guarded_run(tmp_path,monkeypatch):
    data=create_exploration(tmp_path/"data")
    cfg=tmp_path/"cfg.json"
    write_json(cfg,{"provider":"openai_compatible","model":"vision","base_url":"https://example.com/v1",
        "api_key_env":"NO_REAL_KEY","request_interval_seconds":0,
        "budget":{"prices_checked_by_user":True,"max_cny":5,"reserve_per_call_cny":.25,
                  "max_recorded_tokens":5000,"reserve_per_call_tokens":1000}})
    out=tmp_path/"run";make_plan(data,cfg,out,limit=1,size=256)
    class Fake:
        def predict(self,**kwargs):return {"text":'{"answer":"A"}',"usage":{}}
    monkeypatch.setattr("vme.runner.get_model",lambda _:Fake())
    assert run(out,tmp_path,execute=True,progress=lambda _:None)["stop_reason"]=="usage_missing"
    assert run(out,tmp_path,execute=True,progress=lambda _:None)["new_calls"]==0
