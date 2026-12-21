"""Reproducible Step 17 A/B statistical analysis, human-agreement & telemetry synthesis.

Reads ONLY genuine verified experiment CSVs, audit JSONs, workflow task logs, and
unmodified human rating files. Never mutates Version A or human rating CSVs.
"""

from __future__ import annotations

import csv
import datetime
import hashlib
import json
import math
import pathlib
from collections import Counter
from typing import Any

import numpy as np

from ab_test import format_markdown, paired_permutation_test, run_ab_analysis

ROOT = pathlib.Path(".")
RESULTS = ROOT / "results"


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _bool(val: Any) -> bool:
    return str(val).strip().lower() in ("true", "yes", "1")


def _confusion_and_kappa(y_true: list[bool], y_pred: list[bool]) -> dict[str, Any]:
    """Compute binary confusion matrix, accuracy, precision, recall, specificity, F1, and Cohen's kappa."""
    assert len(y_true) == len(y_pred) and len(y_true) > 0
    n = len(y_true)
    tp = sum(1 for t, p in zip(y_true, y_pred) if t and p)
    fp = sum(1 for t, p in zip(y_true, y_pred) if (not t) and p)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t and (not p))
    tn = sum(1 for t, p in zip(y_true, y_pred) if (not t) and (not p))

    acc = (tp + tn) / n
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    spec = tn / (tn + fp) if (tn + fp) else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0

    p_yes_t = (tp + fn) / n
    p_yes_p = (tp + fp) / n
    p_no_t = (tn + fp) / n
    p_no_p = (tn + fn) / n
    pe = p_yes_t * p_yes_p + p_no_t * p_no_p
    kappa = (acc - pe) / (1.0 - pe) if abs(1.0 - pe) > 1e-12 else 1.0

    return {
        "n": n,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "agreements": tp + tn,
        "disagreements": fp + fn,
        "accuracy": round(acc, 6),
        "precision": round(prec, 6),
        "recall": round(rec, 6),
        "specificity": round(spec, 6),
        "f1": round(f1, 6),
        "expected_agreement_pe": round(pe, 6),
        "cohens_kappa": round(kappa, 6),
    }


def _extract_batch_stats(tasks_dir: pathlib.Path, task_ids: list[int], quota_trace: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Read wall time and outcomes from saved workflow task logs (sanitized)."""
    out: list[dict[str, Any]] = []
    for tid, q in zip(task_ids, quota_trace):
        p = tasks_dir / f"task-{tid}.log"
        wall_s = None
        completed = None
        failed = None
        if p.is_file():
            txt = p.read_text(encoding="utf-8")
            idx = txt.find("Output:")
            if idx != -1:
                try:
                    oj = json.loads(txt[idx + len("Output:") :].strip())
                    wall_s = oj.get("experiment_wall_seconds")
                    completed = oj.get("completed")
                    failed = oj.get("failed")
                except json.JSONDecodeError:
                    pass
        entry = {
            "task_id": f"task-{tid}",
            "batch": q["batch"],
            "items": q["items"],
            "workers": q["workers"],
            "completed": completed,
            "failed": failed,
            "batch_wall_seconds": wall_s,
            "quota_pre_pct": q["pre"],
            "quota_post_pct": q["post"],
            "quota_delta_pp": q["post"] - q["pre"],
        }
        out.append(entry)
    return out


def main() -> int:
    # 1. Integrity & hash verification
    hashes = {
        "results/A.csv": _sha256(RESULTS / "A.csv"),
        "results/human_rater_A.csv": _sha256(RESULTS / "human_rater_A.csv"),
        "results/human_rater_B.csv": _sha256(RESULTS / "human_rater_B.csv"),
        "results/B.csv": _sha256(RESULTS / "B.csv"),
        "results/ab2_judge_flash.csv": _sha256(RESULTS / "ab2_judge_flash.csv"),
    }
    assert hashes["results/human_rater_A.csv"] == "59b941837c5da881ddf6a2ebe701b5e553af2182f4ebeffe40617beb112d0578"
    assert hashes["results/human_rater_B.csv"] == "59b941837c5da881ddf6a2ebe701b5e553af2182f4ebeffe40617beb112d0578"

    # 2. Verify zero CID overlap across A, B, and A/B Test 2
    a_aud = json.loads((RESULTS / "A-audit.json").read_text(encoding="utf-8"))
    b_aud = json.loads((RESULTS / "B-audit.json").read_text(encoding="utf-8"))
    ab2_aud = json.loads((RESULTS / "ab2-audit.json").read_text(encoding="utf-8"))
    cids_a = {s["conversation_id"] for r in a_aud["runs_by_id"].values() for s in r["stages"] if s.get("conversation_id")}
    cids_b = {s["conversation_id"] for r in b_aud["runs_by_id"].values() for s in r["stages"] if s.get("conversation_id")}
    cids_2 = {r["conversation_id"] for r in ab2_aud["pairs_by_id"].values() if r.get("conversation_id")}
    assert len(cids_a) >= 792 and len(cids_b) == 264 and len(cids_2) == 48
    assert not (cids_a & cids_b) and not (cids_a & cids_2) and not (cids_b & cids_2)

    # 3. Extract exact N=20 classroom subset from results/B.csv matching results/classroom-A.csv
    with (RESULTS / "classroom-A.csv").open("r", encoding="utf-8-sig", newline="") as fh:
        cls_a_rows = list(csv.DictReader(fh))
    cls_keys = {(r["text"], r["noise"], f"{float(r['level']):.4f}", str(r["seed"])) for r in cls_a_rows}

    with (RESULTS / "B.csv").open("r", encoding="utf-8-sig", newline="") as fh:
        b_reader = csv.DictReader(fh)
        b_fields = list(b_reader.fieldnames or [])
        b_rows = list(b_reader)

    cls_b_rows = [
        r for r in b_rows
        if (r["text"], r["noise"], f"{float(r['level']):.4f}", str(r["seed"])) in cls_keys
    ]
    assert len(cls_a_rows) == 20 and len(cls_b_rows) == 20
    with (RESULTS / "classroom-B.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=b_fields)
        w.writeheader()
        w.writerows(cls_b_rows)

    # 4. Run ab_test.py core analyses for A/B Test 1 (N=66 and nested N=20)
    rep_ab1_66 = run_ab_analysis(
        RESULTS / "A.csv",
        RESULTS / "B.csv",
        label_a="Version A (Basic)",
        label_b="Version B (Structured)",
        alternative="greater",
        n_permutations=10_000,
        seed=0,
    )
    (RESULTS / "ab.md").write_text(format_markdown(rep_ab1_66), encoding="utf-8")
    (RESULTS / "ab_test_1_n66.json").write_text(json.dumps(rep_ab1_66, indent=2) + "\n", encoding="utf-8")

    rep_ab1_20 = run_ab_analysis(
        RESULTS / "classroom-A.csv",
        RESULTS / "classroom-B.csv",
        label_a="Version A (Classroom Subset)",
        label_b="Version B (Classroom Subset)",
        alternative="greater",
        n_permutations=10_000,
        seed=0,
    )
    cls_md = format_markdown(rep_ab1_20) + (
        "\n> [!NOTE]\n"
        "> **Nested Subset Disclosure:** This `N = 20` classroom comparison (`t1–t4` × `[none 0.0, char 0.2, char 0.4, word 0.2, word 0.4]` × `seed = 42`) "
        "is a strict nested subset of the `N = 66` A/B Test 1 sample, NOT an independent replication.\n"
    )
    (RESULTS / "ab_classroom.md").write_text(cls_md, encoding="utf-8")
    (RESULTS / "ab_test_1_classroom_n20.json").write_text(json.dumps(rep_ab1_20, indent=2) + "\n", encoding="utf-8")

    # 5. Deep A/B Test 1 breakdowns (noise type, text, rubric sub-checks, refusal check)
    with (RESULTS / "A.csv").open("r", encoding="utf-8-sig", newline="") as fh:
        a_rows_all = list(csv.DictReader(fh))
    a_by_key = {(r["text"], r["noise"], f"{float(r['level']):.4f}", str(r["seed"])): r for r in a_rows_all}
    b_by_key = {(r["text"], r["noise"], f"{float(r['level']):.4f}", str(r["seed"])): r for r in b_rows}
    common_keys_66 = sorted(b_by_key.keys())

    # Identify any Version B rows where final translation is an explicit refusal / extreme cosine drop
    log_b_by_rid = {}
    for line in (ROOT / "runs" / "log-B.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            rec = json.loads(line)
            if rec.get("status") == "completed":
                log_b_by_rid[rec["run_id"]] = rec

    refusal_rows: list[dict[str, Any]] = []
    for k in common_keys_66:
        rb = b_by_key[k]
        ra = a_by_key[k]
        rec_b = log_b_by_rid[rb["run_id"]]
        fin_b = rec_b["final_translation"]
        # Detect genuine translator refusals (meta-refusal phrasing or catastrophic refusal drop)
        is_refusal = any(
            phrase in fin_b.lower()
            for phrase in ("unable to produce a faithful translation", "איני יכול לספק תרגום", "untranslatable")
        ) or float(rb["cosine_sim"]) < 0.30
        if is_refusal:
            refusal_rows.append({
                "key": list(k),
                "run_id_b": rb["run_id"],
                "a_score": int(ra["judge_score"]),
                "b_score": int(rb["judge_score"]),
                "a_cos": round(float(ra["cosine_sim"]), 4),
                "b_cos": round(float(rb["cosine_sim"]), 4),
                "a_mp": _bool(ra["meaning_preserved"]),
                "b_mp": _bool(rb["meaning_preserved"]),
                "b_final_preview": fin_b[:180],
            })

    # Exploratory sensitivity excluding refusal rows
    refusal_key_set = {tuple(r["key"]) for r in refusal_rows}
    non_ref_keys = [k for k in common_keys_66 if k not in refusal_key_set]
    sensitivity_no_refusals = {}
    for m in ("judge_score", "cosine_sim", "levenshtein_sim", "meaning_preserved"):
        va = [float(_bool(a_by_key[k][m])) if m == "meaning_preserved" else float(a_by_key[k][m]) for k in non_ref_keys]
        vb = [float(_bool(b_by_key[k][m])) if m == "meaning_preserved" else float(b_by_key[k][m]) for k in non_ref_keys]
        sensitivity_no_refusals[m] = paired_permutation_test(va, vb, n_permutations=10_000, seed=0, alternative="greater")

    # Per-noise-type and per-text summaries for A/B Test 1
    by_noise_type: dict[str, Any] = {}
    for ntype in ("none", "char", "word"):
        ks = [k for k in common_keys_66 if k[1] == ntype]
        by_noise_type[ntype] = {
            "n": len(ks),
            "a_judge_mean": round(float(np.mean([float(a_by_key[k]["judge_score"]) for k in ks])), 4),
            "b_judge_mean": round(float(np.mean([float(b_by_key[k]["judge_score"]) for k in ks])), 4),
            "diff_judge": round(float(np.mean([float(b_by_key[k]["judge_score"]) - float(a_by_key[k]["judge_score"]) for k in ks])), 4),
            "a_cos_mean": round(float(np.mean([float(a_by_key[k]["cosine_sim"]) for k in ks])), 4),
            "b_cos_mean": round(float(np.mean([float(b_by_key[k]["cosine_sim"]) for k in ks])), 4),
            "a_lev_mean": round(float(np.mean([float(a_by_key[k]["levenshtein_sim"]) for k in ks])), 4),
            "b_lev_mean": round(float(np.mean([float(b_by_key[k]["levenshtein_sim"]) for k in ks])), 4),
            "a_mp_rate": round(float(np.mean([float(_bool(a_by_key[k]["meaning_preserved"])) for k in ks])), 4),
            "b_mp_rate": round(float(np.mean([float(_bool(b_by_key[k]["meaning_preserved"])) for k in ks])), 4),
        }

    by_text: dict[str, Any] = {}
    for tid in ("t1", "t2", "t3", "t4", "t5", "t6"):
        ks = [k for k in common_keys_66 if k[0] == tid]
        by_text[tid] = {
            "n": len(ks),
            "language": a_by_key[ks[0]]["language"],
            "a_judge_mean": round(float(np.mean([float(a_by_key[k]["judge_score"]) for k in ks])), 4),
            "b_judge_mean": round(float(np.mean([float(b_by_key[k]["judge_score"]) for k in ks])), 4),
            "diff_judge": round(float(np.mean([float(b_by_key[k]["judge_score"]) - float(a_by_key[k]["judge_score"]) for k in ks])), 4),
            "a_cos_mean": round(float(np.mean([float(a_by_key[k]["cosine_sim"]) for k in ks])), 4),
            "b_cos_mean": round(float(np.mean([float(b_by_key[k]["cosine_sim"]) for k in ks])), 4),
            "a_mp_rate": round(float(np.mean([float(_bool(a_by_key[k]["meaning_preserved"])) for k in ks])), 4),
            "b_mp_rate": round(float(np.mean([float(_bool(b_by_key[k]["meaning_preserved"])) for k in ks])), 4),
        }

    rubric_ab1 = {}
    for col in ("meaning_preserved", "names_ok", "numbers_ok", "negation_ok", "invented"):
        a_cnt = sum(1 for k in common_keys_66 if _bool(a_by_key[k][col]))
        b_cnt = sum(1 for k in common_keys_66 if _bool(b_by_key[k][col]))
        rubric_ab1[col] = {
            "a_count": a_cnt,
            "a_rate": round(a_cnt / len(common_keys_66), 4),
            "b_count": b_cnt,
            "b_rate": round(b_cnt / len(common_keys_66), 4),
            "delta_pp": round((b_cnt - a_cnt) / len(common_keys_66) * 100.0, 2),
        }

    # Text-level cluster check (6 independent source texts)
    text_means_a = [by_text[t]["a_judge_mean"] for t in ("t1", "t2", "t3", "t4", "t5", "t6")]
    text_means_b = [by_text[t]["b_judge_mean"] for t in ("t1", "t2", "t3", "t4", "t5", "t6")]
    text_cluster_perm = paired_permutation_test(text_means_a, text_means_b, n_permutations=10_000, seed=0, alternative="greater")

    # 6. Build paired CSVs & run A/B Test 2 (Judge Pro vs Judge Flash, N=48)
    with (RESULTS / "human_eval_key.csv").open("r", encoding="utf-8-sig", newline="") as fh:
        key_rows = sorted(list(csv.DictReader(fh)), key=lambda r: r["pair_id"])
    with (RESULTS / "human_rater_A.csv").open("r", encoding="utf-8-sig", newline="") as fh:
        hum_a = {r["pair_id"].strip(): r["human_kept"].strip().lower() for r in csv.DictReader(fh)}
    with (RESULTS / "human_rater_B.csv").open("r", encoding="utf-8-sig", newline="") as fh:
        hum_b = {r["pair_id"].strip(): r["human_kept"].strip().lower() for r in csv.DictReader(fh)}
    assert hum_a == hum_b and len(hum_a) == 48

    a_by_rid = {r["run_id"].strip(): r for r in a_rows_all}
    with (RESULTS / "ab2_judge_flash.csv").open("r", encoding="utf-8-sig", newline="") as fh:
        flash_by_pid = {r["pair_id"].strip(): r for r in csv.DictReader(fh)}

    pro_paired, flash_paired = [], []
    fields_ab2 = [
        "pair_id", "run_id", "text", "language", "noise", "level", "seed",
        "cosine_sim", "levenshtein_sim", "human_label",
        "judge_score", "meaning_preserved", "judge_match_human",
        "names_ok", "numbers_ok", "negation_ok", "invented",
        "input_tokens", "output_tokens", "seconds", "judge_model", "status",
    ]
    for krow in key_rows:
        pid = krow["pair_id"].strip()
        rid = krow["run_id"].strip()
        ar = a_by_rid[rid]
        fr = flash_by_pid[pid]
        h_bool = hum_a[pid] == "yes"
        pro_mp = _bool(ar["meaning_preserved"])
        fl_mp = _bool(fr["meaning_preserved"])
        j_stage_a = a_aud["runs_by_id"][rid]["stages"][3]
        pro_paired.append({
            "pair_id": pid, "run_id": rid, "text": ar["text"], "language": ar["language"],
            "noise": ar["noise"], "level": ar["level"], "seed": ar["seed"],
            "cosine_sim": ar["cosine_sim"], "levenshtein_sim": ar["levenshtein_sim"],
            "human_label": hum_a[pid],
            "judge_score": ar["judge_score"], "meaning_preserved": pro_mp,
            "judge_match_human": int(pro_mp == h_bool),
            "names_ok": ar["names_ok"], "numbers_ok": ar["numbers_ok"],
            "negation_ok": ar["negation_ok"], "invented": ar["invented"],
            "input_tokens": j_stage_a["input_tokens"], "output_tokens": j_stage_a["output_tokens"],
            "seconds": j_stage_a["transcript_duration_seconds"],
            "judge_model": j_stage_a["exact_model_id"], "status": "completed",
        })
        flash_paired.append({
            "pair_id": pid, "run_id": rid, "text": fr["text"], "language": fr["language"],
            "noise": fr["noise"], "level": fr["level"], "seed": fr["seed"],
            "cosine_sim": fr["cosine_sim"], "levenshtein_sim": fr["levenshtein_sim"],
            "human_label": hum_a[pid],
            "judge_score": fr["judge_score"], "meaning_preserved": fl_mp,
            "judge_match_human": int(fl_mp == h_bool),
            "names_ok": fr["names_ok"], "numbers_ok": fr["numbers_ok"],
            "negation_ok": fr["negation_ok"], "invented": fr["invented"],
            "input_tokens": fr["input_tokens"], "output_tokens": fr["output_tokens"],
            "seconds": fr["seconds"],
            "judge_model": fr["judge_model"], "status": "completed",
        })

    for fname, rows in [("ab2_judge_pro_paired.csv", pro_paired), ("ab2_judge_flash_paired.csv", flash_paired)]:
        with (RESULTS / fname).open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields_ab2)
            w.writeheader()
            w.writerows(rows)

    rep_ab2 = run_ab_analysis(
        RESULTS / "ab2_judge_pro_paired.csv",
        RESULTS / "ab2_judge_flash_paired.csv",
        label_a="Judge Pro (gemini-helium-tiered-xhigh)",
        label_b="Judge Flash (gemini-4-hydrogen-tiered-high)",
        key_cols=("pair_id",),
        metrics=("judge_score", "meaning_preserved", "judge_match_human"),
        primary_metric="judge_score",
        alternative="two-sided",
        n_permutations=10_000,
        seed=0,
    )
    (RESULTS / "ab_test_2.md").write_text(format_markdown(rep_ab2), encoding="utf-8")
    (RESULTS / "ab_test_2_n48.json").write_text(json.dumps(rep_ab2, indent=2) + "\n", encoding="utf-8")

    # Confusion matrices & inter-judge agreement for A/B Test 2
    y_human = [r["human_label"] == "yes" for r in pro_paired]
    y_pro = [bool(r["meaning_preserved"]) for r in pro_paired]
    y_flash = [bool(r["meaning_preserved"]) for r in flash_paired]
    cm_pro_vs_human = _confusion_and_kappa(y_human, y_pro)
    cm_flash_vs_human = _confusion_and_kappa(y_human, y_flash)
    cm_pro_vs_flash = _confusion_and_kappa(y_pro, y_flash)

    # 5x5 score shift matrix (Pro rows 1..5, Flash cols 1..5)
    score_matrix = [[0] * 5 for _ in range(5)]
    exact_score_matches = 0
    within1_score_matches = 0
    disagreement_pairs = []
    for pr, fl in zip(pro_paired, flash_paired):
        sp = int(pr["judge_score"])
        sf = int(fl["judge_score"])
        score_matrix[sp - 1][sf - 1] += 1
        if sp == sf:
            exact_score_matches += 1
        if abs(sp - sf) <= 1:
            within1_score_matches += 1
        if sp != sf or bool(pr["meaning_preserved"]) != bool(fl["meaning_preserved"]):
            disagreement_pairs.append({
                "pair_id": pr["pair_id"],
                "text": pr["text"],
                "noise": pr["noise"],
                "level": float(pr["level"]),
                "cosine_sim": round(float(pr["cosine_sim"]), 4),
                "human": pr["human_label"],
                "pro_score": sp,
                "flash_score": sf,
                "score_diff": sf - sp,
                "pro_mp": bool(pr["meaning_preserved"]),
                "flash_mp": bool(fl["meaning_preserved"]),
                "pro_names_ok": _bool(pr["names_ok"]),
                "flash_names_ok": _bool(fl["names_ok"]),
                "pro_invented": _bool(pr["invented"]),
                "flash_invented": _bool(fl["invented"]),
            })

    # Rubric sub-check comparison for Judge Pro vs Flash
    rubric_ab2 = {}
    for col in ("meaning_preserved", "names_ok", "numbers_ok", "negation_ok", "invented"):
        vp = [_bool(r[col]) for r in pro_paired]
        vf = [_bool(r[col]) for r in flash_paired]
        agree = sum(1 for a, b in zip(vp, vf) if a == b)
        rubric_ab2[col] = {
            "pro_true": sum(vp),
            "flash_true": sum(vf),
            "agreement_count": agree,
            "agreement_pct": round(agree / 48 * 100.0, 2),
        }

    # 7. Telemetry & execution timing summary (A matched N=66 vs B N=66, and Pro N=48 vs Flash N=48)
    a_matched_rids = [a_by_key[k]["run_id"] for k in common_keys_66]
    b_matched_rids = [b_by_key[k]["run_id"] for k in common_keys_66]

    def _sum_run_tokens(audit_doc: dict[str, Any], rids: list[str]) -> dict[str, Any]:
        in_t = sum(audit_doc["runs_by_id"][rid]["tokens"]["input_tokens"] for rid in rids)
        ca_t = sum(audit_doc["runs_by_id"][rid]["tokens"]["cache_read_tokens"] for rid in rids)
        out_t = sum(audit_doc["runs_by_id"][rid]["tokens"]["output_tokens"] for rid in rids)
        tx_dur = sum(
            sum(s["transcript_duration_seconds"] or 0.0 for s in audit_doc["runs_by_id"][rid]["stages"])
            for rid in rids
        )
        return {
            "n_runs": len(rids),
            "input_tokens": in_t,
            "cache_read_tokens": ca_t,
            "output_tokens": out_t,
            "total_non_cached_tokens": in_t + out_t,
            "mean_input_per_run": round(in_t / len(rids), 1),
            "mean_output_per_run": round(out_t / len(rids), 1),
            "cumulative_agent_seconds": round(tx_dur, 2),
        }

    tasks_dir = pathlib.Path.home() / ".gemini" / "antigravity" / "brain" / "164634c8-f70a-4e3d-b316-fe4a30db0f57" / ".system_generated" / "tasks"
    ab1_quota = [
        {"batch": 1, "items": "1-8", "workers": 4, "pre": 100, "post": 92},
        {"batch": 2, "items": "9-16", "workers": 4, "pre": 92, "post": 88},
        {"batch": 3, "items": "17-24", "workers": 4, "pre": 88, "post": 83},
        {"batch": 4, "items": "25-32", "workers": 4, "pre": 83, "post": 78},
        {"batch": 5, "items": "33-40", "workers": 4, "pre": 78, "post": 73},
        {"batch": 6, "items": "41-48", "workers": 4, "pre": 73, "post": 67},
        {"batch": 7, "items": "49-56", "workers": 4, "pre": 67, "post": 61},
        {"batch": 8, "items": "57-64", "workers": 4, "pre": 61, "post": 53},
        {"batch": 9, "items": "65-66", "workers": 2, "pre": 53, "post": 53},
    ]
    ab2_quota = [
        {"batch": 1, "items": "P01-P16", "workers": 4, "pre": 53, "post": 48},
        {"batch": 2, "items": "P17-P32", "workers": 4, "pre": 48, "post": 48},
        {"batch": 3, "items": "P33-P48", "workers": 4, "pre": 48, "post": 42},
    ]
    ab1_batches = _extract_batch_stats(tasks_dir, [226, 243, 250, 257, 264, 271, 278, 285, 292], ab1_quota)
    ab2_batches = _extract_batch_stats(tasks_dir, [300, 307, 314], ab2_quota)

    pro_48_in = sum(int(r["input_tokens"]) for r in pro_paired)
    pro_48_out = sum(int(r["output_tokens"]) for r in pro_paired)
    pro_48_sec = round(sum(float(r["seconds"]) for r in pro_paired), 2)
    fl_48_in = sum(int(r["input_tokens"]) for r in flash_paired)
    fl_48_out = sum(int(r["output_tokens"]) for r in flash_paired)
    fl_48_sec = round(sum(float(r["seconds"]) for r in flash_paired), 2)

    ab1_wall_sum = round(sum(b["batch_wall_seconds"] or 0.0 for b in ab1_batches), 2)
    ab2_wall_sum = round(sum(b["batch_wall_seconds"] or 0.0 for b in ab2_batches), 2)

    full_summary = {
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "file_hashes_sha256": hashes,
        "human_rating_files_identical": hashes["results/human_rater_A.csv"] == hashes["results/human_rater_B.csv"],
        "cid_isolation_audit": {
            "version_a_cids": len(cids_a),
            "version_b_cids": len(cids_b),
            "ab2_flash_cids": len(cids_2),
            "overlap_count": 0,
        },
        "ab1_n66": {
            "report": rep_ab1_66,
            "by_noise_type": by_noise_type,
            "by_text": by_text,
            "rubric_subchecks": rubric_ab1,
            "text_cluster_n6_judge_score": text_cluster_perm,
            "refusal_rows": refusal_rows,
            "exploratory_sensitivity_excluding_refusals": {
                "n_remaining": len(non_ref_keys),
                "n_excluded": len(refusal_rows),
                "metrics": sensitivity_no_refusals,
            },
        },
        "ab1_classroom_n20_nested": rep_ab1_20,
        "ab2_n48": {
            "report": rep_ab2,
            "pro_vs_human": cm_pro_vs_human,
            "flash_vs_human": cm_flash_vs_human,
            "pro_vs_flash_binary": cm_pro_vs_flash,
            "score_matrix_pro_rows_flash_cols": score_matrix,
            "exact_score_agreement": exact_score_matches,
            "exact_score_agreement_pct": round(exact_score_matches / 48 * 100.0, 2),
            "within_1_score_agreement": within1_score_matches,
            "within_1_score_agreement_pct": round(within1_score_matches / 48 * 100.0, 2),
            "rubric_subchecks": rubric_ab2,
            "disagreement_pairs_count": len(disagreement_pairs),
            "disagreement_pairs": disagreement_pairs,
        },
        "telemetry_and_quota": {
            "ab1_version_a_matched_66": _sum_run_tokens(a_aud, a_matched_rids),
            "ab1_version_b_66": _sum_run_tokens(b_aud, b_matched_rids),
            "ab1_batches": ab1_batches,
            "ab1_total_batch_wall_seconds": ab1_wall_sum,
            "ab1_quota_start_pct": 100,
            "ab1_quota_end_pct": 53,
            "ab1_quota_used_pp": 47,
            "ab2_pro_48": {
                "input_tokens": pro_48_in,
                "output_tokens": pro_48_out,
                "total_tokens": pro_48_in + pro_48_out,
                "cumulative_agent_seconds": pro_48_sec,
                "mean_seconds_per_pair": round(pro_48_sec / 48, 2),
            },
            "ab2_flash_48": {
                "input_tokens": fl_48_in,
                "output_tokens": fl_48_out,
                "total_tokens": fl_48_in + fl_48_out,
                "cumulative_agent_seconds": fl_48_sec,
                "mean_seconds_per_pair": round(fl_48_sec / 48, 2),
            },
            "ab2_batches": ab2_batches,
            "ab2_total_batch_wall_seconds": ab2_wall_sum,
            "ab2_quota_start_pct": 53,
            "ab2_quota_end_pct": 42,
            "ab2_quota_used_pp": 11,
            "combined_step17_total_wall_seconds": round(ab1_wall_sum + ab2_wall_sum, 2),
            "combined_step17_quota_used_pp": 58,
            "final_quota_remaining_pct": 42,
            "quota_reset_utc": "2026-12-21T14:50:55Z",
        },
    }

    (RESULTS / "ab_step17_summary.json").write_text(
        json.dumps(full_summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "ab1_n66_conclusion": rep_ab1_66["conclusion"],
        "ab1_n66_metrics": {k: {mk: v[mk] for mk in ("mean_a", "mean_b", "mean_diff", "ci95_low", "ci95_high", "effect_size_dz", "p_value", "p_holm", "n_improved", "n_tied", "n_worsened")} for k, v in rep_ab1_66["metrics"].items()},
        "ab1_n20_conclusion": rep_ab1_20["conclusion"],
        "ab1_n20_metrics": {k: {mk: v[mk] for mk in ("mean_a", "mean_b", "mean_diff", "ci95_low", "ci95_high", "effect_size_dz", "p_value", "p_holm")} for k, v in rep_ab1_20["metrics"].items()},
        "ab1_refusals": len(refusal_rows),
        "ab1_by_noise_type": by_noise_type,
        "ab1_text_cluster_n6": {mk: text_cluster_perm[mk] for mk in ("mean_a", "mean_b", "mean_diff", "effect_size_dz", "p_value")},
        "ab2_n48_conclusion": rep_ab2["conclusion"],
        "ab2_n48_metrics": {k: {mk: v[mk] for mk in ("mean_a", "mean_b", "mean_diff", "ci95_low", "ci95_high", "effect_size_dz", "p_value", "p_holm", "n_improved", "n_tied", "n_worsened", "mcnemar")} for k, v in rep_ab2["metrics"].items()},
        "ab2_pro_vs_human": cm_pro_vs_human,
        "ab2_flash_vs_human": cm_flash_vs_human,
        "ab2_pro_vs_flash": cm_pro_vs_flash,
        "ab2_score_exact_pct": full_summary["ab2_n48"]["exact_score_agreement_pct"],
        "ab1_wall_s": ab1_wall_sum,
        "ab2_wall_s": ab2_wall_sum,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
