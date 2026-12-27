from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import time

from .models import ModelError, get_model, load_env, parse_answer
from .planning import verify_plan
from .storage import append_jsonl, process_lock, read_jsonl, write_json


def utcnow():
    return datetime.now(timezone.utc).isoformat()


def budget_settings(cfg: dict):
    b = cfg.get("budget", {})
    if not b.get("prices_checked_by_user", False):
        raise ValueError("Check current provider prices, then set budget.prices_checked_by_user=true")
    cap, reserve = b.get("max_cny", 0), b.get("reserve_per_call_cny", 0)
    if not 0 < reserve <= cap <= 100:
        raise ValueError("Require 0 < reserve_per_call_cny <= max_cny <= 100")
    project_cap = b.get("project_max_cny", 100)
    if not isinstance(project_cap, (int, float)) or isinstance(project_cap, bool) or not 100 <= project_cap <= 1000:
        raise ValueError("project_max_cny must be between 100 and 1000")
    return float(cap), float(reserve), float(project_cap)


def run(out: Path, project: Path, *, execute: bool = False, retry_errors: bool = False,
        max_new_calls: int | None = None, progress=print):
    load_env(project/".env")
    manifest, trials = verify_plan(out)
    cfg = manifest["model"]
    real = cfg["provider"] != "mock"
    if real and not execute:
        raise ValueError("Real model requests require --execute. Inspect the prepared plan first.")
    cap, reserve, project_cap = budget_settings(cfg) if real else (0.0, 0.0, 100.0)
    token_cap = cfg.get("budget", {}).get("max_recorded_tokens")
    token_reserve = cfg.get("budget", {}).get("reserve_per_call_tokens", 3000)
    if token_cap is not None and (type(token_cap) is not int or type(token_reserve) is not int
                                 or not 0 < token_reserve <= token_cap):
        raise ValueError("Token guard requires integer 0 < reserve_per_call_tokens <= max_recorded_tokens")
    if max_new_calls is not None and max_new_calls <= 0:
        raise ValueError("max_new_calls must be positive")
    client = get_model(cfg)
    ledger = project/"runs"/"budget-ledger.jsonl"
    results_path = out/"results.jsonl"
    # One project-level lock protects the shared 100-CNY reservation ceiling across runs.
    lock_path = project/"runs"/"budget.lock" if real else out/"run.lock"
    with process_lock(lock_path):
        prior = read_jsonl(results_path, repair_tail=True)
        recorded_tokens = sum(r.get("usage", {}).get("total_tokens", 0) or 0 for r in prior)
        missing_usage = any(r.get("status") == "ok" and
                            type(r.get("usage", {}).get("total_tokens")) is not int for r in prior)
        latest = {r["trial_id"]:r for r in prior}
        reservations = read_jsonl(ledger, repair_tail=True) if real else []
        project_reserved = sum(float(x["reserved_cny"]) for x in reservations)
        run_reserved = sum(float(x["reserved_cny"]) for x in reservations if x["plan_id"] == manifest["plan_id"])
        attempts = {}
        for x in reservations:
            if x["plan_id"] == manifest["plan_id"]:
                attempts[x["trial_id"]] = attempts.get(x["trial_id"], 0)+1
        calls = 0
        stop_reason = "completed"
        for trial in trials:
            tid = trial["trial_id"]
            previous = latest.get(tid)
            if previous and (previous["status"] == "ok" or not retry_errors):
                continue
            # An orphan reservation means interruption after reserving and possibly sending.
            if real and attempts.get(tid, 0) > 0 and previous is None and not retry_errors:
                progress(f"Skip uncertain prior request: {tid}. Inspect ledger; explicit --retry-errors required.")
                stop_reason = "uncertain_requests"
                continue
            attempt = max(attempts.get(tid, 0), sum(x["trial_id"] == tid for x in prior))+1
            if attempt > cfg.get("max_attempts_per_trial", 2):
                continue
            if max_new_calls is not None and calls >= max_new_calls:
                stop_reason = "call_limit"
                break
            if real and token_cap is not None:
                if missing_usage:
                    stop_reason = "usage_missing"
                    break
                if recorded_tokens + token_reserve > token_cap:
                    stop_reason = "token_limit"
                    break
            if real and (run_reserved+reserve > cap+1e-9 or project_reserved+reserve > project_cap+1e-9):
                stop_reason = "budget_limit"
                break
            if real:
                append_jsonl(ledger, {"at": utcnow(), "plan_id": manifest["plan_id"],
                    "trial_id": tid, "attempt": attempt, "reserved_cny": reserve,
                    "model": cfg["model"], "run_dir": str(out.resolve())})
                attempts[tid] = attempt
                run_reserved += reserve
                project_reserved += reserve
            calls += 1
            started = time.monotonic()
            result = {"trial_id": tid, "plan_id": manifest["plan_id"], "attempt": attempt,
                      "at": utcnow(), "mock": not real, "reserved_cny": reserve}
            try:
                response = client.predict(system=manifest["system_prompt"], prompt=trial["prompt"],
                                          image=out/trial["image"] if trial["image"] else None,
                                          choices=trial["choices"])
                index, mode = parse_answer(response["text"], len(trial["choices"]))
                # Truncation is not accepted as a valid answer even if a partial string resembles one.
                if response.get("finish_reason") == "length":
                    index, mode = None, "truncated"
                result.update(response)
                result.update({"status": "ok", "predicted_index": index, "parse_mode": mode,
                    "predicted_content": trial["choices"][index] if index is not None else None,
                    "correct": index == trial["correct_index"] if index is not None else False})
                usage = response.get("usage", {})
                rates = cfg.get("pricing_cny_per_million_tokens", {})
                input_n, output_n = usage.get("prompt_tokens"), usage.get("completion_tokens")
                if isinstance(input_n, (int, float)) and isinstance(output_n, (int, float)) and "input" in rates and "output" in rates:
                    result["estimated_usage_cost_cny"] = (input_n*rates["input"]+output_n*rates["output"])/1e6
                    result["estimate_exceeds_reservation"] = result["estimated_usage_cost_cny"] > reserve
            except ModelError as exc:
                result.update({"status": "error", "error": str(exc), "correct": None})
            result["elapsed_seconds"] = round(time.monotonic()-started, 3)
            append_jsonl(results_path, result)
            latest[tid] = result
            returned_tokens = result.get("usage", {}).get("total_tokens")
            if type(returned_tokens) is int:
                recorded_tokens += returned_tokens
            elif result["status"] == "ok":
                missing_usage = True
            progress(f"[{len(latest)}/{len(trials)}] {trial['item_id']} {trial['condition']} "
                     f"perm={trial['permutation']} status={result['status']}")
            # Fail fast on configuration/API errors; resume requires explicit retry for that trial.
            if result["status"] == "error":
                stop_reason = "api_error"
                break
            if result.get("estimate_exceeds_reservation"):
                stop_reason = "reservation_too_low"
                break
            if real and token_cap is not None and missing_usage:
                stop_reason = "usage_missing"
                break
            if real and token_cap is not None and type(returned_tokens) is int and returned_tokens > token_reserve:
                stop_reason = "token_reservation_too_low"
                break
            delay = cfg.get("request_interval_seconds", 0.5) if real else 0
            if delay:
                time.sleep(min(max(delay, 0), 10))
        pending = len(trials)-sum(r["status"] == "ok" for r in latest.values())
        if stop_reason == "completed" and pending:
            stop_reason = "pending_or_failed_trials"
        status = {"updated_at": utcnow(), "new_calls": calls, "n_trials": len(trials),
                  "n_ok": sum(r["status"] == "ok" for r in latest.values()),
                  "n_errors": sum(r["status"] != "ok" for r in latest.values()),
                  "stop_reason": stop_reason, "run_reserved_cny": round(run_reserved, 6),
                  "project_reserved_cny": round(project_reserved, 6),
                  "recorded_tokens": recorded_tokens, "token_stop_threshold": token_cap,
                  "mock": not real, "budget_note": "Reservations are conservative user estimates, not a provider billing cap. No refunds, including failed/uncertain calls."}
        write_json(out/"status.json", status)
        return status

