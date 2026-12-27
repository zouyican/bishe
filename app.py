"""Local exploration dashboard. Opening this page never calls a paid model."""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/"src"))
from vme.fixtures import create_demo
from vme.planning import make_plan, verify_plan
from vme.models import load_env
from vme.reporting import report
from vme.runner import run
from vme.schema import load_dataset, LETTERS
from vme.storage import read_json, read_jsonl

st.set_page_config(page_title="视觉数学评测 Demo", page_icon="📐", layout="wide")
st.title("视觉数学评测工作台")
st.caption("原图 · 空白图 · 切块打乱 · 数学条件改图 · 选项打乱")
st.info("本阶段无需训练模型。界面可以免费运行模拟评测；真实 API 请求由你在终端显式启动。")


def fresh_run(prefix="demo"):
    return ROOT/"runs"/(prefix+"-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f"))


def command_for(path: Path):
    # Commands use literal paths; generated run names contain no shell metacharacters.
    st.code(f'cd "{ROOT}"\n.\\.venv\\Scripts\\python.exe -m vme run "{path}" --execute --max-new-calls 2', language="powershell")


quick, data_tab, prepare_tab, result_tab = st.tabs(["① 免费试跑", "② 查看数据", "③ 准备模型实验", "④ 查看结果"])
with quick:
    st.subheader("先确认整条流程能跑通")
    st.write("附带 8 道合成样题：4 道函数图像题、4 道平面几何题，每题都有程序验证的改图答案。它们用于检查流程，不代表公开基准成绩。")
    st.write("模拟模型始终选择 A，用来直观看到选项打乱后的变化；它不具备数学解题能力。")
    if st.button("免费生成样题并完成模拟评测", type="primary"):
        try:
            with st.spinner("生成图片、执行模拟请求、汇总结果…"):
                dataset = ROOT/"data/demo/items.jsonl"
                if not dataset.exists(): create_demo(dataset.parent)
                out = fresh_run()
                manifest = make_plan(dataset, ROOT/"configs/mock.json", out, limit=8)
                status = run(out, ROOT, progress=lambda text: None)
                summary = report(out)
                st.session_state["latest_run"] = str(out)
            st.success(f"完成 {status['n_ok']} 次免费模拟请求。结果：{out}")
            st.json({"题目数": summary["n_items"], "完成请求": summary["completed_trials"], "真实模型调用": 0})
        except Exception as exc:
            st.error(str(exc))
    st.markdown("[模型开通与费用说明](https://help.aliyun.com/zh/model-studio/vision)")
    st.write("完整步骤见项目根目录 README.md。当前不需要购买 GPU、下载模型权重或充值大额套餐。")

with data_tab:
    datasets = sorted(ROOT.glob("data/**/items.jsonl"))
    if not datasets:
        st.write("先在第一个页面生成免费样题，或按 docs/DATA.md 导入公开数据。")
    else:
        selected = ROOT/st.selectbox("数据集文件", [str(p.relative_to(ROOT)) for p in datasets])
        try:
            items = load_dataset(selected)
            st.write(f"共 {len(items)} 题；含已声明验证依据的改图：{sum('counterfactual' in x for x in items)} 题。")
            choice = st.selectbox("题目", [item["id"] for item in items])
            item = next(item for item in items if item["id"] == choice)
            st.write(item["question"])
            for i, text in enumerate(item["choices"]): st.write(f"{LETTERS[i]}. {text}")
            cols = st.columns(2)
            cols[0].image(str(selected.parent/item["image"]), caption="原图", width=420)
            if "counterfactual" in item:
                cf = {**item, **item["counterfactual"]}
                cols[1].image(str(selected.parent/cf["image"]), caption="改图", width=420)
                if cf["question"] != item["question"]: cols[1].write(cf["question"])
            with st.expander("参考答案与验证依据"):
                st.write("原答案：", item["choices"][item["answer"]])
                if "counterfactual" in item:
                    st.write("新答案：", cf["choices"][cf["answer"]])
                    st.json(cf["verification"])
            st.caption("unknown / null 表示未标注，不自动猜测题目难度或图像必要性。")
        except Exception as exc:
            st.error(str(exc))

with prepare_tab:
    st.subheader("准备实验，不发送模型请求")
    st.write("先复制 configs/qwen.example.json 为 configs/qwen.local.json，填写当前视觉模型 ID、核对价格并设置预算。API Key 放在 .env，界面不会展示它。")
    datasets = sorted(ROOT.glob("data/**/items.jsonl"))
    configs = sorted((ROOT/"configs").glob("*.json"))
    if datasets:
        with st.form("prepare"):
            dataset = ROOT/st.selectbox("数据", [str(p.relative_to(ROOT)) for p in datasets], key="prepare_data")
            config = ROOT/"configs"/st.selectbox("模型配置", [p.name for p in configs],
                                  index=next((i for i,p in enumerate(configs) if p.name=="mock.json"),0))
            c1,c2,c3 = st.columns(3)
            limit = c1.number_input("题目数上限", min_value=1, max_value=1000, value=8)
            perms = c2.number_input("原图选项打乱次数", min_value=0, max_value=20, value=3)
            seed = c3.number_input("随机种子", min_value=0, value=2027)
            conditions = st.multiselect("图片条件", ["original","blank","shuffled","counterfactual"],
                                       default=["original","blank","shuffled","counterfactual"])
            submitted = st.form_submit_button("生成固定实验计划")
        if submitted:
            try:
                out = fresh_run("experiment")
                manifest = make_plan(dataset, config, out, limit=limit, permutations=perms,
                                     seed=seed, conditions=tuple(conditions))
                st.session_state["latest_run"] = str(out)
                b = manifest["model"].get("budget", {})
                st.success(f"计划已保存：{out}")
                st.json({"题目": manifest["n_items"], "计划请求": manifest["n_trials"],
                    "声明预留费用": manifest["n_trials"]*b.get("reserve_per_call_cny", 0),
                    "本次预算": b.get("max_cny", 0), "已发送请求": 0})
                if manifest["model"]["provider"] != "mock": command_for(out)
            except Exception as exc:
                st.error(str(exc))
    else:
        st.write("请先生成或导入数据。")

with result_tab:
    runs = sorted([p.parent for p in (ROOT/"runs").glob("*/manifest.json")], reverse=True)
    if not runs:
        st.write("还没有实验计划。先运行免费 demo。")
    else:
        last = st.session_state.get("latest_run")
        idx = next((i for i,p in enumerate(runs) if str(p)==last), 0)
        selected_run = ROOT/"runs"/st.selectbox("实验", [p.name for p in runs], index=idx)
        try:
            manifest, trials = verify_plan(selected_run)
            mock = manifest["model"]["provider"] == "mock"
            st.warning("模拟输出：不能用于衡量真实模型能力。" if mock else "真实模型实验；请结合完成率和样本范围解释结果。")
            if mock and st.button("运行 / 继续该免费模拟实验"):
                run(selected_run, ROOT, progress=lambda text: None)
            if not mock:
                st.write("真实 API 请求请在终端显式执行。以下命令先只请求两次，检查成功后再继续。")
                command_for(selected_run)
            if st.button("刷新并导出报告") or (selected_run/"results.jsonl").exists():
                summary = report(selected_run)
                c1,c2,c3 = st.columns(3)
                c1.metric("题目", summary["n_items"])
                c2.metric("完成 / 计划请求", f"{summary['completed_trials']} / {summary['planned_trials']}")
                c3.metric("API 错误", summary["api_errors"])
                import pandas as pd
                directory = selected_run/"reports"
                acc = pd.read_csv(directory/"accuracy.csv")
                overall = acc[acc.dimension == "all"]
                if not overall.empty:
                    st.bar_chart(overall.set_index("variant")[["accuracy"]])
                st.dataframe(acc, use_container_width=True)
                st.write("同题配对下降（百分点）")
                paired = pd.read_csv(directory/"paired.csv")
                st.dataframe(paired[paired.dimension=="all"], use_container_width=True)
                with st.expander("解释边界与汇总"):
                    for warning in summary["warnings"]: st.write(warning)
                    st.json(summary)
                st.download_button("下载独立 HTML 报告", (directory/"report.html").read_bytes(),
                                   file_name=selected_run.name+"-report.html", mime="text/html")
                st.write(f"完整 CSV、案例及 HTML：{directory}")
            with st.expander("查看实际发给模型的图片与提示词"):
                labels = [f"{t['item_id']} / {t['condition']} / perm={t['permutation']}" for t in trials]
                trial_label = st.selectbox("请求", labels)
                t = trials[labels.index(trial_label)]
                st.image(str(selected_run/t["image"]), width=420)
                st.code(t["prompt"])
        except Exception as exc:
            st.error(str(exc))

