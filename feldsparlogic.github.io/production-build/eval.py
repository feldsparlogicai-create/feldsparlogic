"""Re-runnable evaluation. Writes eval_results.json; nothing is hardcoded.
Usage: python eval.py"""
from __future__ import annotations
import json, time, yaml
from ingest import load_corpus
from retrieve import Retriever, is_answerable

def run() -> dict:
    cfg = yaml.safe_load(open("config.yaml"))
    qs = json.load(open(__import__("pathlib").Path(__file__).parent/"data"/"eval_questions.json", encoding="utf-8"))
    r = Retriever(load_corpus(), cfg["model_name"]); r.search("warm-up")
    rows, lat = [], []
    for item in qs:
        t = time.perf_counter(); hits = r.search(item["q"], 3); lat.append((time.perf_counter() - t) * 1000)
        ok = lambda h: h.chunk.doc == item["doc"] and h.chunk.section == item["section"]
        rows.append({**item, "top_score": round(hits[0].score, 3), "answered": is_answerable(hits, cfg["threshold"]),
                     "hit1": ok(hits[0]), "hit3": any(ok(h) for h in hits),
                     "top1": f'{hits[0].chunk.doc} / {hits[0].chunk.section}'})
    ins, oos = [x for x in rows if x["doc"]], [x for x in rows if not x["doc"]]
    out = {"n_in_scope": len(ins), "n_out_of_scope": len(oos), "threshold": cfg["threshold"], "model": cfg["model_name"],
           "hit_at_1": sum(x["hit1"] for x in ins) / len(ins), "hit_at_3": sum(x["hit3"] for x in ins) / len(ins),
           "refusal_accuracy": sum(not x["answered"] for x in oos) / len(oos),
           "false_refusal_rate": sum(not x["answered"] for x in ins) / len(ins),
           "avg_latency_ms": sum(lat) / len(lat), "rows": rows}
    json.dump(out, open("eval_results.json", "w"), indent=1)
    return out

if __name__ == "__main__":
    o = run()
    print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in o.items() if k != "rows"})
