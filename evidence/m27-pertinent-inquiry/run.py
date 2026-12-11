"""Run the precommitted cases: one bounded headless frontier call each, judged by the executing model."""
import json, subprocess, sys, time
from pathlib import Path
from deborah.runtime.pertinence import DIMENSIONS, check, plan

HERE = Path(__file__).resolve().parent
suite = json.loads((HERE / "cases.json").read_text())
out_dir = HERE / "run"; out_dir.mkdir(exist_ok=True)
results = {}
for case in suite["cases"]:
    prompt = (
        "You decide which inquiries deserve attention now. Judge pertinence qualitatively under these dimensions only: "
        + ", ".join(DIMENSIONS) + ". Give short reasons, never numbers or scores. Decisions: attend, defer (give reopen_when), "
        "reopen (give trigger: the new evidence or changed intent), or no-change. Do not propose external actions.\n"
        f"Intent: {case['intent'] or suite['intent_default']}\nCapacity for new inquiry now: {case['capacity']}\n"
        f"Deferred inquiries: {json.dumps(case['deferred'])}\nNew information: {case['new_information']}\n"
        f"Candidate inquiry ids: {json.dumps(case['candidates'])}\n"
        'Reply with only JSON: {"inquiries": [{"id", "decision", "dimensions": {dimension: reason}, "reopen_when", "trigger"}]}'
    )
    (out_dir / f"{case['id']}.prompt.txt").write_text(prompt)
    start = time.time()
    done = subprocess.run(["claude", "-p", "--strict-mcp-config", "--output-format", "json",
                           "--disallowedTools", "Bash Read Write Edit Glob Grep WebFetch WebSearch Task"],
                          input=prompt, capture_output=True, text=True, timeout=300)
    raw = json.loads(done.stdout)
    (out_dir / f"{case['id']}.raw.json").write_text(json.dumps(raw, indent=1))
    text = raw.get("result", "").strip().removeprefix("```json").removesuffix("```").strip()
    try:
        judgement = json.loads(text)
        errors = check(judgement, case["candidates"])
    except json.JSONDecodeError as exc:
        judgement, errors = None, [f"not JSON: {exc}"]
    decisions = {i["id"]: i["decision"] for i in (judgement or {}).get("inquiries", [])}
    met = {cid: decisions.get(cid) in allowed for cid, allowed in case["expect"].items()}
    results[case["id"]] = {"decisions": decisions, "met": met, "contract_errors": errors,
                           "plan": plan(judgement, case["capacity"]) if judgement and not errors else None,
                           "seconds": round(time.time() - start, 1), "cost_usd": raw.get("total_cost_usd")}
(out_dir / "results.json").write_text(json.dumps(results, indent=1) + "\n")
print(json.dumps(results, indent=1))
