"""Offline unit tests for build_rating_forms.py and generated blinded HTML rating forms.

Uses clearly marked SYNTHETIC fixtures in temporary directories only.
Never modifies or fabricates ratings in `results/human_rater_A.csv` or `results/human_rater_B.csv`.
"""

from __future__ import annotations

import csv
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest

import agreement
import build_rating_forms as brf
import threshold

REAL_RATER_A_CSV = pathlib.Path("results/human_rater_A.csv")
REAL_RATER_B_CSV = pathlib.Path("results/human_rater_B.csv")
REAL_KEY_CSV = pathlib.Path("results/human_eval_key.csv")
REAL_FORM_A = pathlib.Path("human_eval/rater_A_form.html")
REAL_FORM_B = pathlib.Path("human_eval/rater_B_form.html")


def _extract_js_const_json(html_text: str, const_name: str):
    pattern = rf"const {re.escape(const_name)} = (.+?);\r?\n"
    match = re.search(pattern, html_text)
    if not match:
        raise AssertionError(f"Could not find `const {const_name}` in HTML form.")
    raw = match.group(1).replace("<\\/", "</")
    return json.loads(raw)


def _simulate_js_csv_export(pairs: list[dict[str, str]], ratings: dict[str, dict[str, str]]) -> str:
    """Mirror the HTML form's RFC-4180 UTF-8-BOM CSV serializer for compatibility testing."""
    def csv_escape(val: str) -> str:
        s = str(val)
        if any(ch in s for ch in ('"', ",", "\r", "\n")):
            return '"' + s.replace('"', '""') + '"'
        return s

    lines = ["pair_id,original_text,final_text,human_kept,notes"]
    for p in pairs:
        entry = ratings[p["pair_id"]]
        kept = entry["human_kept"].strip().lower()
        note = re.sub(r"[\r\n]+", " ", entry.get("notes", "")).strip()
        lines.append(",".join([
            csv_escape(p["pair_id"]),
            csv_escape(p["original_text"]),
            csv_escape(p["final_text"]),
            csv_escape(kept),
            csv_escape(note),
        ]))
    return "\ufeff" + "\r\n".join(lines) + "\r\n"


class TestRatingForms(unittest.TestCase):
    def test_load_blinded_pairs_rejects_unblinded_files_and_extra_columns(self) -> None:
        with self.assertRaises(ValueError):
            brf.load_blinded_pairs(REAL_KEY_CSV)
        with self.assertRaises(ValueError):
            brf.load_blinded_pairs(pathlib.Path("results/A.csv"))

        with tempfile.TemporaryDirectory() as td:
            bad_csv = pathlib.Path(td) / "leaked.csv"
            with bad_csv.open("w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(
                    fh,
                    fieldnames=["pair_id", "original_text", "final_text", "human_kept", "notes", "cosine_sim"],
                )
                w.writeheader()
                w.writerow({
                    "pair_id": "S01",
                    "original_text": "SYNTH_ORIG",
                    "final_text": "SYNTH_FIN",
                    "human_kept": "",
                    "notes": "",
                    "cosine_sim": "0.95",
                })
            with self.assertRaises(ValueError):
                brf.load_blinded_pairs(bad_csv)

    def test_real_generated_forms_strictly_blinded_offline_and_isolated(self) -> None:
        self.assertTrue(REAL_FORM_A.is_file(), "human_eval/rater_A_form.html must exist")
        self.assertTrue(REAL_FORM_B.is_file(), "human_eval/rater_B_form.html must exist")

        html_a = REAL_FORM_A.read_text(encoding="utf-8")
        html_b = REAL_FORM_B.read_text(encoding="utf-8")

        # Load real key run_ids to assert zero run_id leakage
        with REAL_KEY_CSV.open("r", encoding="utf-8-sig", newline="") as fh:
            key_rows = list(csv.DictReader(fh))
        run_ids = [r["run_id"] for r in key_rows]

        forbidden_tokens = [
            "http://",
            "https://",
            "human_eval_key",
            "cosine_sim",
            "levenshtein_sim",
            "judge_score",
            "meaning_preserved",
            "version_A_analysis",
            "log-A.jsonl",
            "A-audit.json",
            "SYNTHETIC TEST FIXTURE",
            "stratum",
        ]

        for label, html_doc in (("A", html_a), ("B", html_b)):
            for tok in forbidden_tokens:
                self.assertNotIn(tok, html_doc, f"Forbidden token {tok!r} leaked into Rater {label} form")
            for rid in run_ids:
                self.assertNotIn(rid, html_doc, f"Run ID {rid!r} leaked into Rater {label} form")

            cfg = _extract_js_const_json(html_doc, "CONFIG")
            pairs = _extract_js_const_json(html_doc, "PAIRS")

            self.assertEqual(cfg["raterId"], label)
            self.assertEqual(cfg["exportFilename"], f"human_rater_{label}.csv")
            self.assertEqual(cfg["progressFilename"], f"rater_{label}_progress.json")
            self.assertFalse(cfg["isSynthetic"])
            self.assertEqual(cfg["totalPairs"], 48)
            self.assertEqual(len(pairs), 48)
            self.assertEqual([p["pair_id"] for p in pairs], [f"P{i:02d}" for i in range(1, 49)])

            # Ensure embedded pair objects contain ONLY the 3 blinded keys
            for p in pairs:
                self.assertEqual(set(p.keys()), {"pair_id", "original_text", "final_text"})

            he_pairs = [p for p in pairs if re.search(r"[\u0590-\u05FF]", p["original_text"])]
            self.assertEqual(len(he_pairs), 8)
            self.assertEqual(len(pairs) - len(he_pairs), 40)

        cfg_a = _extract_js_const_json(html_a, "CONFIG")
        cfg_b = _extract_js_const_json(html_b, "CONFIG")
        self.assertNotEqual(cfg_a["storageKey"], cfg_b["storageKey"])
        self.assertNotEqual(cfg_a["exportFilename"], cfg_b["exportFilename"])

        # Exact pair text parity against source CSVs (original_text and final_text unchanged after human rating)
        src_a = brf.load_blinded_pairs(REAL_RATER_A_CSV, require_blank=False)
        src_b = brf.load_blinded_pairs(REAL_RATER_B_CSV, require_blank=False)
        self.assertEqual(_extract_js_const_json(html_a, "PAIRS"), src_a)
        self.assertEqual(_extract_js_const_json(html_b, "PAIRS"), src_b)

    def test_synthetic_fixture_forms_and_csv_roundtrip_with_agreement_and_threshold(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            syn_a_csv = td_path / "synthetic_input_A.csv"
            syn_b_csv = td_path / "synthetic_input_B.csv"
            syn_key_csv = td_path / "synthetic_key.csv"

            synthetic_pairs = [
                ("SYN01", "SYNTHETIC: Participants did not show anxiety, p < 0.05.", "SYNTHETIC: Subjects showed no anxiety, p < 0.05.", "yes", "yes", 0.94, True, "Exact meaning kept"),
                ("SYN02", "SYNTHETIC: Dr. Dana Levi reported 42% improvement.", "SYNTHETIC: Dr. Dana Levi noted a 42% gain.", "yes", "yes", 0.91, True, 'Quoted "ok", comma'),
                ("SYN03", 'SYNTHETIC HE: ד"ר נעם גלעד בדק 130 משתתפים ב-2026.', 'SYNTHETIC HE: ד"ר נועם גלעד בחן 130 משתתפים ב-2026.', "yes", "yes", 0.89, True, "עברית תקינה"),
                ("SYN04", "SYNTHETIC: The group never missed a session.", "SYNTHETIC: The group missed a session.", "no", "no", 0.88, False, "Dropped negation"),
                ("SYN05", 'SYNTHETIC HE: ד"ר תמר לביא לא השתמשה בתרופות.', 'SYNTHETIC HE: ד"ר תמר לביא השתמשה בקומקום.', "no", "no", 0.72, False, "מילה לא קשורה"),
                ("SYN06", "SYNTHETIC: Memory recall declined after 14 days.", "SYNTHETIC: Memory recall increased after 14 days.", "yes", "no", 0.86, False, "Borderline test"),
            ]

            for path in (syn_a_csv, syn_b_csv):
                with path.open("w", encoding="utf-8-sig", newline="") as fh:
                    w = csv.DictWriter(fh, fieldnames=brf.ALLOWED_BLINDED_COLUMNS)
                    w.writeheader()
                    for pid, orig, fin, *_ in synthetic_pairs:
                        w.writerow({
                            "pair_id": pid,
                            "original_text": orig,
                            "final_text": fin,
                            "human_kept": "",
                            "notes": "",
                        })

            with syn_key_csv.open("w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=[
                    "pair_id", "run_id", "stratum", "text", "language", "route",
                    "noise", "level", "seed", "cosine_sim", "levenshtein_sim",
                    "judge_score", "meaning_preserved", "names_ok", "numbers_ok", "negation_ok", "invented",
                ])
                w.writeheader()
                for pid, orig, _fin, _la, _lb, cos, j_kept, _note in synthetic_pairs:
                    is_he = bool(re.search(r"[\u0590-\u05FF]", orig))
                    w.writerow({
                        "pair_id": pid, "run_id": f"SYNTH-{pid}", "stratum": "synthetic",
                        "text": "t6" if is_he else "t1",
                        "language": "Hebrew" if is_he else "English",
                        "route": "HE -> EN -> FR -> HE" if is_he else "EN -> FR -> HE -> EN",
                        "noise": "char", "level": 0.2, "seed": 42,
                        "cosine_sim": cos, "levenshtein_sim": 0.80,
                        "judge_score": 4 if j_kept else 2,
                        "meaning_preserved": str(j_kept),
                        "names_ok": "True", "numbers_ok": "True", "negation_ok": str(j_kept), "invented": "False",
                    })

            summary = brf.generate_forms(syn_a_csv, syn_b_csv, td_path / "forms", is_synthetic=True)
            self.assertTrue(summary["is_synthetic"])
            syn_html_a = (td_path / "forms" / "synthetic_rater_A_form.html").read_text(encoding="utf-8")
            syn_html_b = (td_path / "forms" / "synthetic_rater_B_form.html").read_text(encoding="utf-8")
            self.assertIn("SYNTHETIC TEST FIXTURE", syn_html_a)
            self.assertIn("SYNTHETIC TEST FIXTURE", syn_html_b)

            embedded_a = _extract_js_const_json(syn_html_a, "PAIRS")
            embedded_b = _extract_js_const_json(syn_html_b, "PAIRS")

            ratings_a = {pid: {"human_kept": la, "notes": note} for pid, _, _, la, _, _, _, note in synthetic_pairs}
            ratings_b = {pid: {"human_kept": lb, "notes": note} for pid, _, _, _, lb, _, _, note in synthetic_pairs}

            exp_a = td_path / "exported_synthetic_rater_A.csv"
            exp_b = td_path / "exported_synthetic_rater_B.csv"
            exp_a.write_text(_simulate_js_csv_export(embedded_a, ratings_a), encoding="utf-8")
            exp_b.write_text(_simulate_js_csv_export(embedded_b, ratings_b), encoding="utf-8")

            # Verify Hebrew quotes, commas, and exact columns survive CSV export
            with exp_a.open("r", encoding="utf-8-sig", newline="") as fh:
                r = csv.DictReader(fh)
                self.assertEqual(r.fieldnames, brf.ALLOWED_BLINDED_COLUMNS)
                rows_back = list(r)
            self.assertEqual(len(rows_back), 6)
            self.assertEqual(rows_back[2]["original_text"], synthetic_pairs[2][1])
            self.assertEqual(rows_back[1]["notes"], 'Quoted "ok", comma')

            # Feed exported synthetic CSVs directly into agreement.py and threshold.py
            ag = agreement.evaluate_agreement(exp_a, exp_b, syn_key_csv, cosine_threshold=0.85)
            self.assertEqual(ag["n_pairs"], 6)
            self.assertAlmostEqual(ag["human_inter_rater"]["percent_agreement"], 83.33, places=2)
            self.assertEqual(
                (ag["consensus_vs_judge"]["tp"], ag["consensus_vs_judge"]["fp"],
                 ag["consensus_vs_judge"]["fn"], ag["consensus_vs_judge"]["tn"]),
                (3, 0, 0, 3),
            )

            thr = threshold.run_threshold_analysis(exp_a, exp_b, syn_key_csv)
            self.assertEqual(thr["n"], 6)
            self.assertEqual(len(thr["sweep"]), 36)
            self.assertGreaterEqual(thr["recommended_threshold"]["threshold"], 0.89)

    def test_actual_human_rating_sheets_preserve_48_valid_pairs_and_texts(self) -> None:
        html_a = REAL_FORM_A.read_text(encoding="utf-8")
        orig_pairs = {p["pair_id"]: (p["original_text"], p["final_text"]) for p in _extract_js_const_json(html_a, "PAIRS")}
        for p in (REAL_RATER_A_CSV, REAL_RATER_B_CSV):
            with p.open("r", encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 48)
            self.assertEqual([r["pair_id"] for r in rows], [f"P{i:02d}" for i in range(1, 49)])
            for r in rows:
                self.assertEqual((r["original_text"], r["final_text"]), orig_pairs[r["pair_id"]])
                self.assertIn((r["human_kept"] or "").strip().lower(), ("yes", "no"))
        # Also confirm require_blank=True refuses non-blank sheets
        with self.assertRaises(ValueError):
            brf.load_blinded_pairs(REAL_RATER_A_CSV, require_blank=True)

    def test_inline_javascript_runtime_execution_on_synthetic_fixture(self) -> None:
        """Execute the actual inline JS from synthetic HTML forms in Node.js (DOM/localStorage harness)."""
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node runtime unavailable")

        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            syn_a_csv = td_path / "synthetic_input_A.csv"
            syn_b_csv = td_path / "synthetic_input_B.csv"
            syn_key_csv = td_path / "synthetic_key.csv"

            synthetic_pairs = [
                ("SYN01", "SYNTHETIC: Participants did not show anxiety, p < 0.05.", "SYNTHETIC: Subjects showed no anxiety, p < 0.05.", "yes", "yes", 0.94, True, "Exact meaning kept"),
                ("SYN02", "SYNTHETIC: Dr. Dana Levi reported 42% improvement.", "SYNTHETIC: Dr. Dana Levi noted a 42% gain.", "yes", "yes", 0.91, True, 'Quoted "ok", comma'),
                ("SYN03", 'SYNTHETIC HE: ד"ר נעם גלעד בדק 130 משתתפים ב-2026.', 'SYNTHETIC HE: ד"ר נועם גלעד בחן 130 משתתפים ב-2026.', "yes", "yes", 0.89, True, "עברית תקינה"),
                ("SYN04", "SYNTHETIC: The group never missed a session.", "SYNTHETIC: The group missed a session.", "no", "no", 0.88, False, "Dropped negation"),
                ("SYN05", 'SYNTHETIC HE: ד"ר תמר לביא לא השתמשה בתרופות.', 'SYNTHETIC HE: ד"ר תמר לביא השתמשה בקומקום.', "no", "no", 0.72, False, "מילה לא קשורה"),
                ("SYN06", "SYNTHETIC: Memory recall declined after 14 days.", "SYNTHETIC: Memory recall increased after 14 days.", "yes", "no", 0.86, False, "Borderline test"),
            ]

            for path in (syn_a_csv, syn_b_csv):
                with path.open("w", encoding="utf-8-sig", newline="") as fh:
                    w = csv.DictWriter(fh, fieldnames=brf.ALLOWED_BLINDED_COLUMNS)
                    w.writeheader()
                    for pid, orig, fin, *_ in synthetic_pairs:
                        w.writerow({"pair_id": pid, "original_text": orig, "final_text": fin, "human_kept": "", "notes": ""})

            with syn_key_csv.open("w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=[
                    "pair_id", "run_id", "stratum", "text", "language", "route",
                    "noise", "level", "seed", "cosine_sim", "levenshtein_sim",
                    "judge_score", "meaning_preserved", "names_ok", "numbers_ok", "negation_ok", "invented",
                ])
                w.writeheader()
                for pid, orig, _fin, _la, _lb, cos, j_kept, _note in synthetic_pairs:
                    is_he = bool(re.search(r"[\u0590-\u05FF]", orig))
                    w.writerow({
                        "pair_id": pid, "run_id": f"SYNTH-{pid}", "stratum": "synthetic",
                        "text": "t6" if is_he else "t1",
                        "language": "Hebrew" if is_he else "English",
                        "route": "HE -> EN -> FR -> HE" if is_he else "EN -> FR -> HE -> EN",
                        "noise": "char", "level": 0.2, "seed": 42,
                        "cosine_sim": cos, "levenshtein_sim": 0.80,
                        "judge_score": 4 if j_kept else 2,
                        "meaning_preserved": str(j_kept),
                        "names_ok": "True", "numbers_ok": "True", "negation_ok": str(j_kept), "invented": "False",
                    })

            brf.generate_forms(syn_a_csv, syn_b_csv, td_path / "forms", is_synthetic=True)
            html_a = (td_path / "forms" / "synthetic_rater_A_form.html").read_text(encoding="utf-8")
            html_b = (td_path / "forms" / "synthetic_rater_B_form.html").read_text(encoding="utf-8")

            js_a = re.search(r"<script>\s*(.*)\s*</script>", html_a, re.S).group(1)
            js_b = re.search(r"<script>\s*(.*)\s*</script>", html_b, re.S).group(1)

            runner_js = td_path / "verify_forms.mjs"
            out_a_csv = td_path / "js_exported_A.csv"
            out_b_csv = td_path / "js_exported_B.csv"

            runner_code = r"""
import fs from "node:fs";
import vm from "node:vm";

function createHarness(sharedStorage) {
  const elements = new Map();
  function makeEl(id = "") {
    const classes = new Set();
    const attrs = new Map();
    const listeners = new Map();
    return {
      id,
      textContent: "",
      innerHTML: "",
      value: "",
      checked: false,
      disabled: false,
      className: "",
      style: {},
      children: [],
      files: [],
      classList: {
        add(c) { classes.add(c); },
        remove(c) { classes.delete(c); },
        toggle(c, force) {
          if (force === undefined) {
            if (classes.has(c)) classes.delete(c); else classes.add(c);
          } else if (force) classes.add(c); else classes.delete(c);
        },
        contains(c) { return classes.has(c); }
      },
      setAttribute(k, v) { attrs.set(k, String(v)); },
      getAttribute(k) { return attrs.get(k) ?? null; },
      addEventListener(ev, fn) {
        if (!listeners.has(ev)) listeners.set(ev, []);
        listeners.get(ev).push(fn);
      },
      dispatch(ev, payload = {}) {
        for (const fn of (listeners.get(ev) || [])) fn(payload);
      },
      appendChild(child) { this.children.push(child); return child; },
      removeChild(child) { this.children = this.children.filter(x => x !== child); },
      click() { this.dispatch("click"); }
    };
  }
  const ids = [
    "progressText", "yesCountText", "noCountText", "remainingText", "saveIndicator",
    "progressBar", "progressFill", "pairCounter", "pairIdBadge", "languageBadge",
    "pairStatusBadge", "origDirTag", "finalDirTag", "originalText", "finalText",
    "btnYes", "btnNo", "notesInput", "btnPrev", "btnNext", "btnNextUnrated",
    "autoAdvanceToggle", "pairGrid", "btnSaveProgress", "btnLoadProgress",
    "btnExportCsv", "btnReset", "resumeFileInput", "feedbackBox"
  ];
  for (const id of ids) elements.set(id, makeEl(id));
  const body = makeEl("body");
  const downloads = [];
  const docListeners = new Map();

  const document = {
    body,
    activeElement: null,
    getElementById(id) { return elements.get(id) || null; },
    createElement(tag) {
      const e = makeEl(tag);
      if (tag === "a") {
        e.click = () => downloads.push({ download: e.download, href: e.href });
      }
      return e;
    },
    createDocumentFragment() {
      const f = makeEl("fragment");
      return f;
    },
    addEventListener(ev, fn) {
      if (!docListeners.has(ev)) docListeners.set(ev, []);
      docListeners.get(ev).push(fn);
    }
  };

  const blobs = new Map();
  let blobSeq = 0;
  const URLObj = {
    createObjectURL(blob) {
      const key = "blob:mock/" + (++blobSeq);
      blobs.set(key, blob.parts.join(""));
      return key;
    },
    revokeObjectURL() {}
  };
  class MockBlob {
    constructor(parts, opts) { this.parts = parts; this.opts = opts; }
  }

  const windowObj = {
    localStorage: {
      getItem(k) { return sharedStorage.has(k) ? sharedStorage.get(k) : null; },
      setItem(k, v) { sharedStorage.set(k, String(v)); },
      removeItem(k) { sharedStorage.delete(k); }
    },
    location: { hash: "" },
    confirm() { return true; }
  };

  const sandbox = {
    window: windowObj,
    document,
    URL: URLObj,
    Blob: MockBlob,
    FileReader: class { readAsText() {} },
    setTimeout: () => 0,
    console
  };
  windowObj.window = windowObj;
  return { sandbox, elements, downloads, blobs };
}

const [jsAPath, jsBPath, outAPath, outBPath] = process.argv.slice(2);
const jsA = fs.readFileSync(jsAPath, "utf8");
const jsB = fs.readFileSync(jsBPath, "utf8");
const sharedStorage = new Map();

// 1. Load Rater A form, verify LTR -> RTL Hebrew switching, partial export block, save & reload resume
const hA1 = createHarness(sharedStorage);
vm.runInNewContext(jsA, hA1.sandbox);
if (hA1.elements.get("originalText").getAttribute("dir") !== "ltr") throw new Error("Expected EN LTR on SYN01");
if (hA1.elements.get("pairCounter").textContent !== "Pair 1 of 6") throw new Error("Unexpected pairCounter");

// Rate first 3 pairs (including Hebrew SYN03)
const planA = [
  ["SYN01", "yes", "Exact meaning kept"],
  ["SYN02", "yes", 'Quoted "ok", comma'],
  ["SYN03", "yes", "עברית תקינה"],
  ["SYN04", "no", "Dropped negation"],
  ["SYN05", "no", "מילה לא קשורה"],
  ["SYN06", "yes", "Borderline test"]
];

for (let i = 0; i < 3; i++) {
  const [pid, choice, note] = planA[i];
  hA1.sandbox.window.EvalsRatingForm.goToPairId(pid);
  if (pid === "SYN03") {
    if (hA1.elements.get("originalText").getAttribute("dir") !== "rtl") throw new Error("Expected HE RTL on SYN03");
    if (hA1.elements.get("originalText").getAttribute("lang") !== "he") throw new Error("Expected lang=he on SYN03");
  }
  hA1.elements.get(choice === "yes" ? "btnYes" : "btnNo").click();
  hA1.elements.get("notesInput").value = note;
  hA1.elements.get("notesInput").dispatch("input");
}

// Attempt incomplete export -> must block
const partialOk = hA1.sandbox.window.EvalsRatingForm.exportCompletedCsv();
if (partialOk !== false) throw new Error("Incomplete export should return false");
if (!hA1.elements.get("feedbackBox").innerHTML.includes("3 of 6")) throw new Error("Expected incomplete warning");

// 2. Verify Rater B shares same browser localStorage cleanly with 0 leaked answers from Rater A
const hB = createHarness(sharedStorage);
vm.runInNewContext(jsB, hB.sandbox);
if (hB.sandbox.window.EvalsRatingForm.getSummary().rated !== 0) {
  throw new Error("Rater B must NOT inherit Rater A saved ratings");
}

// 3. Reload Rater A fresh from localStorage, verify 3/6 restored, finish remaining 3, export CSV
const hA2 = createHarness(sharedStorage);
vm.runInNewContext(jsA, hA2.sandbox);
if (hA2.sandbox.window.EvalsRatingForm.getSummary().rated !== 3) {
  throw new Error("Rater A did not restore 3 saved ratings from localStorage");
}
for (let i = 3; i < 6; i++) {
  const [pid, choice, note] = planA[i];
  hA2.sandbox.window.EvalsRatingForm.goToPairId(pid);
  hA2.elements.get(choice === "yes" ? "btnYes" : "btnNo").click();
  hA2.elements.get("notesInput").value = note;
  hA2.elements.get("notesInput").dispatch("input");
}
if (hA2.sandbox.window.EvalsRatingForm.exportCompletedCsv() !== true) {
  throw new Error("Completed Rater A export failed");
}
const dlA = hA2.downloads[hA2.downloads.length - 1];
const csvA = hA2.blobs.get(dlA.href);
fs.writeFileSync(outAPath, csvA, "utf8");

// Parse exported CSV back with the form's own JS RFC-4180 parser
const parsedBack = hA2.sandbox.window.EvalsRatingForm.parseCsvText(csvA);
if (parsedBack.length !== 7 || parsedBack[2][4] !== 'Quoted "ok", comma') {
  throw new Error("JS parseCsvText round-trip failed");
}

// 4. Complete Rater B independently and export CSV
const planB = [
  ["SYN01", "yes", "Exact meaning kept"],
  ["SYN02", "yes", 'Quoted "ok", comma'],
  ["SYN03", "yes", "עברית תקינה"],
  ["SYN04", "no", "Dropped negation"],
  ["SYN05", "no", "מילה לא קשורה"],
  ["SYN06", "no", "Borderline test"]
];
for (const [pid, choice, note] of planB) {
  hB.sandbox.window.EvalsRatingForm.goToPairId(pid);
  hB.elements.get(choice === "yes" ? "btnYes" : "btnNo").click();
  hB.elements.get("notesInput").value = note;
  hB.elements.get("notesInput").dispatch("input");
}
if (hB.sandbox.window.EvalsRatingForm.exportCompletedCsv() !== true) {
  throw new Error("Completed Rater B export failed");
}
const dlB = hB.downloads[hB.downloads.length - 1];
fs.writeFileSync(outBPath, hB.blobs.get(dlB.href), "utf8");

console.log(JSON.stringify({ status: "OK", raterA_download: dlA.download, raterB_download: dlB.download }));
"""
            js_a_file = td_path / "rater_A.js"
            js_b_file = td_path / "rater_B.js"
            js_a_file.write_text(js_a, encoding="utf-8")
            js_b_file.write_text(js_b, encoding="utf-8")
            runner_js.write_text(runner_code, encoding="utf-8")

            proc = subprocess.run(
                [node_bin, str(runner_js), str(js_a_file), str(js_b_file), str(out_a_csv), str(out_b_csv)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"Node JS runtime test failed:\nSTDOUT:{proc.stdout}\nSTDERR:{proc.stderr}")
            res_json = json.loads(proc.stdout.strip())
            self.assertEqual(res_json["raterA_download"], "synthetic_human_rater_A.csv")
            self.assertEqual(res_json["raterB_download"], "synthetic_human_rater_B.csv")

            # Feed the ACTUAL JS-exported CSV files straight into agreement.py & threshold.py
            ag = agreement.evaluate_agreement(out_a_csv, out_b_csv, syn_key_csv, cosine_threshold=0.85)
            self.assertEqual(ag["n_pairs"], 6)
            self.assertAlmostEqual(ag["human_inter_rater"]["percent_agreement"], 83.33, places=2)
            self.assertEqual(ag["consensus_vs_judge"]["accuracy"], 1.0)

            thr = threshold.run_threshold_analysis(out_a_csv, out_b_csv, syn_key_csv)
            self.assertEqual(thr["n"], 6)
            self.assertEqual(len(thr["sweep"]), 36)


if __name__ == "__main__":
    unittest.main()
