from pathlib import Path
import shutil

from streamlit.testing.v1 import AppTest


def test_dashboard_renders_existing_data_and_results():
    app = Path(__file__).resolve().parents[1]/"app.py"
    result = AppTest.from_file(str(app),default_timeout=40).run()
    assert not result.exception
    assert result.title[0].value == "视觉数学评测工作台"
    assert len(result.tabs) == 4
    assert any("免费生成" in b.label for b in result.button)


def test_free_button_executes_full_pipeline_and_rerenders(tmp_path):
    root = Path(__file__).resolve().parents[1]
    (tmp_path/"configs").mkdir()
    shutil.copyfile(root/"configs/mock.json", tmp_path/"configs/mock.json")
    source = (root/"app.py").read_text(encoding="utf-8")
    source = source.replace("ROOT = Path(__file__).resolve().parent", f"ROOT = Path({str(tmp_path)!r})")
    script = tmp_path/"dashboard_test.py"
    script.write_text(source, encoding="utf-8")
    app = AppTest.from_file(str(script), default_timeout=45).run()
    assert not app.exception
    app.button[0].click().run(timeout=45)
    assert not app.exception
    app.run(timeout=45)
    assert not app.exception
    import json
    reports = list((tmp_path/"runs").glob("*/reports/summary.json"))
    assert len(reports) == 1
    summary = json.loads(reports[0].read_text(encoding="utf-8"))
    assert summary["completed_trials"] == 56 and summary["mock"]

