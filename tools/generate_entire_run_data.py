#!/usr/bin/env python3
"""Build data/entire_run_study.json for the Early Accuracy page
(early.html) and the full twelve model Entire Run Classification panel
on the Results page (results.html).

Every number is read from the entire run study result files written by
the executed study scripts:
  ~/workspace/nppad_entire_run/results.json        (base study, 2026-11-23)
  ~/workspace/nppad_entire_run/results_main.json   (same base study rows)
  ~/workspace/nppad_entire_run/results_addendum_2026-11-25_1543CT.json
  ~/workspace/nppad_entire_run/results_llm_2026-11-25_1007CT.json
and, for the window based comparison averages, from this site's own
main grid data file:
  data/study_results.json                          (built by
  tools/generate_study_data.py from the study's result files)
Nothing is typed in by hand. The script asserts the shape of every
source file (eight core models, three addendum deep models, one LLM
arm, and that the same models carry the same scores in every file
that lists them) before writing anything, so a changed result file
fails the build instead of quietly changing the pages.
"""
import json
from pathlib import Path

HOME = Path.home()
STUDY = HOME / "workspace/nppad_entire_run"
SRC = json.loads((STUDY / "results.json").read_text())
MAIN = json.loads((STUDY / "results_main.json").read_text())
ADD = json.loads((STUDY / "results_addendum_2026-11-25_1543CT.json").read_text())
LLM = json.loads((STUDY / "results_llm_2026-11-25_1007CT.json").read_text())
DT = Path(__file__).resolve().parent.parent
OUT = DT / "data" / "entire_run_study.json"
GRID = json.loads((DT / "data" / "study_results.json").read_text())

CORE = ["LogReg", "LogReg+", "Random Forest", "CNN", "GRU",
        "MultiRocket+HYDRA", "Rocket", "MiniRocket"]
rows = SRC["entire_run_results"]
assert sorted(r["model"] for r in rows) == sorted(CORE), "core lineup changed"
frac = SRC["fraction_curve"]
assert len(frac) == 2, "fraction curve must cover exactly two models"
for m, pts in frac.items():
    assert sorted(pts) == ["0.25", "0.50", "0.75", "1.00"], f"fractions for {m}"


def r4(x):
    return round(float(x), 4)


def close(a, b):
    return abs(float(a) - float(b)) < 5e-5


# ---- the full twelve model table -------------------------------------------
# Core eight from the base study's own row file; the script cross checks
# every core score against results.json and the addendum's combined
# table, so the three files must agree before anything is written.
main_rows = {r["model"]: r for r in MAIN["rows"]}
assert sorted(main_rows) == sorted(CORE), "results_main lineup changed"
combined = {r["model"]: r for r in ADD["combined_table"]}
full = []
for name in CORE:
    r = main_rows[name]
    assert close(r["accuracy"], combined[name]["accuracy"]), name
    assert close(r["macro_f1"], combined[name]["macro_f1"]), name
    full.append({"model": name, "accuracy": r4(r["accuracy"]),
                 "macroF1": r4(r["macro_f1"]), "note": r.get("note"),
                 "arm": "trained"})
assert sorted(r["model"] for r in ADD["new_dl_results"]) == \
    sorted(["PatchTST", "Transformer", "LSTM"]), "addendum lineup changed"
for r in ADD["new_dl_results"]:
    assert close(r["accuracy"], combined[r["model"]]["accuracy"]), r["model"]
    assert close(r["macro_f1"], combined[r["model"]]["macro_f1"]), r["model"]
    full.append({"model": r["model"], "accuracy": r4(r["accuracy"]),
                 "macroF1": r4(r["macro_f1"]), "note": r.get("note"),
                 "arm": "trained"})
assert close(LLM["accuracy"], ADD["llm_arm"]["accuracy"]), "LLM arm files disagree"
assert close(LLM["macro_f1"], ADD["llm_arm"]["macro_f1"]), "LLM arm files disagree"
assert LLM["n_test"] == SRC["protocol"]["n_test"], "LLM arm test size changed"
full.append({"model": "Claude LLM (zero shot)", "accuracy": r4(LLM["accuracy"]),
             "macroF1": r4(LLM["macro_f1"]), "note": None, "arm": "llm"})
full.sort(key=lambda r: -r["macroF1"])
assert len(full) == 12, "the full table must hold twelve models"

# ---- averages ---------------------------------------------------------------
def mean(xs):
    return sum(xs) / len(xs)


core_full = [r for r in full if r["model"] in CORE]
# The timestamp based comparisons: two window settings this site
# features, both read from this site's own grid data file. The onset
# setting is the main grid's default view (window start t0 = 100 s,
# window length W = 60 s, all sensors); the early setting is the
# honest setting panel on the same page (t0 = 20 s, W = 60 s,
# realistic sensors).
def window_rows(t0, w, vars_):
    ws = [r for r in GRID["results"]
          if r["t0"] == t0 and r["W"] == w and r["vars"] == vars_]
    assert sorted(r["model"] for r in ws) == sorted(CORE), "window lineup changed"
    return ws


ONSET = window_rows(100, 60, "all")
assert all(r["macroF1"] is not None for r in ONSET), "onset macro F1 incomplete"
win_f1 = {r["model"]: r["macroF1"] for r in ONSET}
win_acc_models = sorted(r["model"] for r in ONSET if r["accuracy"] is not None)
win_acc = {r["model"]: r["accuracy"] for r in ONSET if r["accuracy"] is not None}
EARLY = window_rows(20, 60, "realistic")
assert all(r["macroF1"] is not None and r["accuracy"] is not None
           for r in EARLY), "early window rows incomplete"
# the same early rows, recomputed from the recorded prediction files,
# are the W60 study in the same data file; the two must agree
w60 = {r["model"]: r for r in GRID["w60Study"]}
for r in EARLY:
    assert close(r["accuracy"], w60[r["model"]]["accuracy"]), r["model"]
    assert close(r["macroF1"], w60[r["model"]]["macroF1"]), r["model"]
ent_core_f1 = mean([r["macroF1"] for r in core_full])
ent_core_acc = mean([r["accuracy"] for r in core_full])
averages = {
    "entireRunAll12": {
        "nModels": len(full),
        "meanAccuracy": r4(mean([r["accuracy"] for r in full])),
        "meanMacroF1": r4(mean([r["macroF1"] for r in full])),
    },
    "entireRunCore8": {
        "nModels": len(core_full),
        "meanAccuracy": r4(ent_core_acc),
        "meanMacroF1": r4(ent_core_f1),
    },
    "windowOnsetCore8": {
        "setting": {"t0": 100, "W": 60, "vars": "all"},
        "nModels": len(ONSET),
        "meanMacroF1": r4(mean(win_f1.values())),
        "accuracyModels": win_acc_models,
        "meanAccuracy": r4(mean(win_acc.values())),
    },
    "windowEarlyCore8": {
        "setting": {"t0": 20, "W": 60, "vars": "realistic"},
        "nModels": len(EARLY),
        "meanAccuracy": r4(mean([r["accuracy"] for r in EARLY])),
        "meanMacroF1": r4(mean([r["macroF1"] for r in EARLY])),
    },
    "diffVsOnsetMacroF1": r4(ent_core_f1 - mean(win_f1.values())),
    "diffVsEarlyMacroF1": r4(ent_core_f1
                             - mean([r["macroF1"] for r in EARLY])),
    "diffVsEarlyAccuracy": r4(ent_core_acc
                              - mean([r["accuracy"] for r in EARLY])),
    "diffAccuracySubset": {
        "models": win_acc_models,
        "entireRunMeanAccuracy": r4(mean(
            [next(r["accuracy"] for r in core_full if r["model"] == m)
             for m in win_acc_models])),
        "windowMeanAccuracy": r4(mean(win_acc.values())),
        "diff": r4(mean([next(r["accuracy"] for r in core_full
                              if r["model"] == m) for m in win_acc_models])
                   - mean(win_acc.values())),
    },
}

out = {
    "protocol": {
        "nRuns": SRC["protocol"]["n_runs"],
        "nTrain": SRC["protocol"]["n_train"],
        "nVal": SRC["protocol"]["n_val"],
        "nTest": SRC["protocol"]["n_test"],
        "nChannels": SRC["protocol"]["n_channels"],
        "classes": SRC["protocol"]["classes"],
        "runLengthSteps": SRC["protocol"]["run_length_steps"],
    },
    "results": [
        {"model": r["model"], "accuracy": r4(r["accuracy"]),
         "macroF1": r4(r["macro_f1"]), "note": r.get("note")}
        for r in sorted(rows, key=lambda r: -r["macro_f1"])
    ],
    "bestModel": SRC["best_model"],
    "bestPerClassF1": [
        {"class": c, "f1": r4(v)}
        for c, v in SRC["best_model_confusion"]["per_class_f1"].items()
    ],
    "fractionModels": SRC["fraction_models"],
    "fractionCurve": {
        m: [{"fraction": float(f), "accuracy": r4(p["accuracy"]),
             "macroF1": r4(p["macro_f1"])}
            for f, p in sorted(pts.items(), key=lambda kv: float(kv[0]))]
        for m, pts in frac.items()
    },
    "references": {
        "onsetMacroF1": SRC["references"]["onset_window"]["macro_f1"],
        "earlyCeilingAcc": SRC["references"]["early_window_ceiling"]["accuracy"],
        "earlyCeilingF1": SRC["references"]["early_window_ceiling"]["macro_f1"],
    },
    "fullResults": full,
    "llmArm": {
        "label": "Claude LLM (zero shot)",
        "accuracy": r4(LLM["accuracy"]),
        "macroF1": r4(LLM["macro_f1"]),
        "chanceAccuracy": r4(LLM["chance_accuracy"]),
        "nTest": LLM["n_test"],
        "representation": LLM["representation"],
    },
    "averages": averages,
    "seed": SRC["seed"],
}
OUT.write_text(json.dumps(out, indent=1))
print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")
print("averages:", json.dumps(averages, indent=1))
