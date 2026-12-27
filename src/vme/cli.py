from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .fixtures import create_demo
from .importers import download_mathvista, import_canonical, import_mathvista
from .planning import make_plan
from .reporting import report
from .runner import run
from .schema import load_dataset
from .storage import read_json

PROJECT = Path(__file__).resolve().parents[2]


def parser():
    p = argparse.ArgumentParser(description="Visual math paired-evaluation demo (no training needed)")
    sub = p.add_subparsers(dest="command", required=True)
    x = sub.add_parser("demo", help="Generate synthetic mathematical fixtures")
    x.add_argument("--out", type=Path, default=PROJECT/"data/demo")
    x = sub.add_parser("exploration", help="Generate 24 verified synthetic items across three topics")
    x.add_argument("--out", type=Path, default=PROJECT/"data/exploration-24")
    x = sub.add_parser("validate", help="Validate normalized JSONL and local image references")
    x.add_argument("dataset", type=Path)
    x = sub.add_parser("audit", help="Run image-free option rules, duplicate and image checks without any API")
    x.add_argument("dataset", type=Path)
    x.add_argument("--out", type=Path, required=True)
    x = sub.add_parser("import-mathvista", help="Import official local MathVista JSON + image directory")
    x.add_argument("--metadata", type=Path, required=True)
    x.add_argument("--images", type=Path, required=True)
    x.add_argument("--out", type=Path, required=True)
    x.add_argument("--limit", type=int, default=100)
    x = sub.add_parser("download-mathvista", help="Optional small public-data download via HF viewer")
    x.add_argument("--out", type=Path, required=True)
    x.add_argument("--limit", type=int, default=20)
    x.add_argument("--split", choices=["testmini", "test"], default="testmini")
    x.add_argument("--max-scan", type=int, default=200)
    x = sub.add_parser("download-public-pilot", help="20 official MathVista images via the official linked GitHub repository")
    x.add_argument("--metadata", type=Path, required=True)
    x.add_argument("--out", type=Path, required=True)
    x.add_argument("--seed", type=int, default=2027)
    x = sub.add_parser("import-jsonl", help="Import a normalized benchmark with local images")
    x.add_argument("source", type=Path)
    x.add_argument("--out", type=Path, required=True)
    x = sub.add_parser("prepare", help="Freeze sample selection, images, prompts, option mappings")
    x.add_argument("--dataset", type=Path, required=True)
    x.add_argument("--model", type=Path, default=PROJECT/"configs/mock.json")
    x.add_argument("--out", type=Path, required=True)
    x.add_argument("--limit", type=int, default=20)
    x.add_argument("--seed", type=int, default=2027)
    x.add_argument("--size", type=int, default=768)
    x.add_argument("--grid", type=int, default=4)
    x.add_argument("--permutations", type=int, default=3)
    x.add_argument("--conditions", nargs="+", default=["original", "blank", "shuffled", "counterfactual"])
    x.add_argument("--skip-condition-for", nargs=2, action="append", default=[], metavar=("ITEM_ID", "CONDITION"))
    x = sub.add_parser("run", help="Run/resume; paid calls require --execute")
    x.add_argument("run_dir", type=Path)
    x.add_argument("--execute", action="store_true")
    x.add_argument("--retry-errors", action="store_true")
    x.add_argument("--max-new-calls", type=int)
    x = sub.add_parser("prepare-review", help="Freeze an independent model answer-review plan")
    x.add_argument("--dataset", type=Path, required=True)
    x.add_argument("--model", type=Path, required=True)
    x.add_argument("--out", type=Path, required=True)
    x.add_argument("--limit", type=int, default=20)
    x.add_argument("--seed", type=int, default=2027)
    x = sub.add_parser("report", help="Export CSV, JSON and standalone HTML report")
    x.add_argument("run_dir", type=Path)
    x = sub.add_parser("compare", help="Compare identical-input runs with documented errata views; no API calls")
    x.add_argument("run_dirs", nargs="+", type=Path)
    x.add_argument("--out", type=Path, required=True)
    x.add_argument("--errata", type=Path)
    x.add_argument("--exclude-item", nargs="*", default=[])
    sub.add_parser("budget", help="Show project-wide conservative request reservations")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command == "demo":
            print(create_demo(args.out))
        elif args.command == "exploration":
            from .exploration import create_exploration
            print(create_exploration(args.out))
        elif args.command == "validate":
            items = load_dataset(args.dataset)
            print(json.dumps({"valid": True, "items": len(items), "counterfactual_items": sum("counterfactual" in t for t in items)}, ensure_ascii=False))
        elif args.command == "audit":
            from .baselines import image_free_audit
            result = image_free_audit(args.dataset,args.out)
            print(json.dumps({"n_items":result["n_items"],"numeric_eligible":result["numeric_eligible"],
                              "duplicate_blank_input_groups":result["duplicate_blank_input_groups"],
                              "report":str(args.out/"baseline-report.html"),"model_requests":0},ensure_ascii=False,indent=2))
        elif args.command == "import-mathvista":
            print(import_mathvista(args.metadata, args.images, args.out, args.limit))
        elif args.command == "download-mathvista":
            print(download_mathvista(args.out, args.limit, args.split, args.max_scan))
        elif args.command == "download-public-pilot":
            from .publicdata import download_public_pilot
            print(download_public_pilot(args.metadata,args.out,args.seed))
        elif args.command == "import-jsonl":
            print(import_canonical(args.source, args.out))
        elif args.command == "prepare":
            skipped = {}
            for item_id, condition in args.skip_condition_for:
                skipped.setdefault(item_id, set()).add(condition)
            manifest = make_plan(args.dataset, args.model, args.out, limit=args.limit,
                seed=args.seed, size=args.size, grid=args.grid, permutations=args.permutations,
                conditions=tuple(args.conditions), skip_conditions_by_item=skipped)
            cfg = manifest["model"]
            b = cfg.get("budget", {})
            print(json.dumps({"plan_id": manifest["plan_id"], "n_items": manifest["n_items"],
                "n_trials": manifest["n_trials"], "provider": cfg["provider"], "model": cfg["model"],
                "all_calls_reserved_cny": manifest["n_trials"]*b.get("reserve_per_call_cny", 0),
                "run_budget_cny": b.get("max_cny", 0), "note": "Prepare sends no model requests."}, ensure_ascii=False, indent=2))
        elif args.command == "run":
            status = run(args.run_dir, PROJECT, execute=args.execute, retry_errors=args.retry_errors,
                         max_new_calls=args.max_new_calls)
            report(args.run_dir)
            if read_json(args.run_dir/"manifest.json").get("purpose") == "independent_answer_review":
                from .review import export_review
                export_review(args.run_dir)
            print(json.dumps(status, ensure_ascii=False, indent=2))
            return 2 if status["stop_reason"] in ("api_error", "reservation_too_low") else 0
        elif args.command == "report":
            print(json.dumps(report(args.run_dir), ensure_ascii=False, indent=2))
            if read_json(args.run_dir/"manifest.json").get("purpose") == "independent_answer_review":
                from .review import export_review
                export_review(args.run_dir)
        elif args.command == "compare":
            from .comparison import compare_runs
            result=compare_runs(args.run_dirs,args.out,args.errata,set(args.exclude_item))
            print(json.dumps({"runs":len(result["runs"]),"excluded_item_ids":result["excluded_item_ids"],
                              "report":str(args.out/"comparison.html"),"api_requests":0},ensure_ascii=False,indent=2))
        elif args.command == "prepare-review":
            from .review import prepare_review
            manifest = prepare_review(args.dataset, args.model, args.out, args.limit, args.seed)
            print(json.dumps({"purpose": manifest["purpose"], "n_trials": manifest["n_trials"],
                              "plan_id": manifest["plan_id"], "sent_requests": 0}, indent=2))
        elif args.command == "budget":
            from .storage import read_jsonl
            rows = read_jsonl(PROJECT/"runs/budget-ledger.jsonl")
            print(json.dumps({"reserved_cny": sum(x["reserved_cny"] for x in rows),
                "attempts_reserved": len(rows), "project_ceiling_cny": 100,
                "note": "Conservative declared reservations, not actual provider billing. Never delete ledger to reset spending."}, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

