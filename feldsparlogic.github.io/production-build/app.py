"""Gradio UI: Chat, Upload, Evaluation, How it works."""
from __future__ import annotations
import json, os, re, yaml
from pathlib import Path
import gradio as gr
from ingest import load_corpus, load_file
from retrieve import Retriever, confidence, is_answerable

CFG = yaml.safe_load(open("config.yaml"))
RET = Retriever(load_corpus(), CFG["model_name"])
REFUSAL = "**I couldn't find this in the provided documents.** Try rephrasing, or ask about the handbook, returns or IT security policies."
_llm = None

def highlight(text: str, query: str) -> str:
    """Mark the sentence sharing the most words with the query."""
    sents = re.split(r"(?<=[.!?])\s+", text); q = set(re.findall(r"\w{4,}", query.lower()))
    best = max(sents, key=lambda s: len(q & set(re.findall(r"\w{4,}", s.lower()))))
    return " ".join(f"<mark>{s}</mark>" if s == best else s for s in sents)

def generate(query: str, hits) -> str:
    """OPTIONAL small open model; loaded lazily so the default path stays fast."""
    global _llm
    from transformers import pipeline
    _llm = _llm or pipeline("text-generation", model=CFG["llm_name"])
    ctx = "\n".join(f"[{i}] {h.chunk.text}" for i, h in enumerate(hits, 1))
    msg = [{"role": "user", "content": f"Answer ONLY from the context, cite [n].\nContext:\n{ctx}\nQuestion: {query}"}]
    return _llm(msg, max_new_tokens=150)[0]["generated_text"][-1]["content"]

def answer(query: str, use_llm: bool, retr: Retriever = RET) -> str:
    if not query or not query.strip():
        return "Please type a question."
    hits = retr.search(query.strip(), CFG["top_k"])
    if not is_answerable(hits, CFG["threshold"]):
        return f"{REFUSAL}\n\n*Confidence: Low (best score {hits[0].score:.2f})*" if hits else REFUSAL
    top = hits[0]; out = [f"**Confidence: {confidence(top.score, CFG['threshold'])}** (score {top.score:.2f})\n"]
    if use_llm:
        try: out.append(generate(query, hits) + "\n")
        except Exception as e: out.append(f"*Written answer unavailable ({type(e).__name__}); showing passages.*\n")
    for i, h in enumerate(hits, 1):
        loc = f"p.{h.chunk.page}" if h.chunk.page else h.chunk.section
        out.append(f"**[{i}] {h.chunk.doc} - {loc}** (score {h.score:.2f})\n> {highlight(h.chunk.text, query)}\n")
    return "\n".join(out)

def index_upload(path):
    if path is None: return None, "Please choose a file."
    try: chunks = load_file(path)
    except Exception as e: return None, f"Could not read file: {e}"
    return Retriever(chunks, CFG["model_name"]), f"Indexed {len(chunks)} passages for this session only."

def ask_upload(q, retr, use_llm):
    return "Upload and index a file first." if retr is None else answer(q, use_llm, retr)

def eval_md() -> str:
    if not os.path.exists("eval_results.json"): return "No results yet. Run `python eval.py` and restart."
    r = json.load(open("eval_results.json"))
    head = (f"**Measured by eval.py** (model `{r['model']}`, threshold {r['threshold']}) on fictional data\n\n"
            f"| Metric | Value |\n|---|---|\n| Hit@1 | {r['hit_at_1']:.0%} |\n| Hit@3 | {r['hit_at_3']:.0%} |\n"
            f"| Refusal accuracy ({r['n_out_of_scope']} out-of-scope) | {r['refusal_accuracy']:.0%} |\n"
            f"| False refusals (in-scope) | {r['false_refusal_rate']:.0%} |\n| Avg retrieval latency | {r['avg_latency_ms']:.0f} ms |\n\n")
    rows = "| Question | Expected | Top-1 | Hit@3 |\n|---|---|---|---|\n" + "\n".join(
        f"| {x['q']} | {x['doc'] and x['doc']+' / '+x['section'] or 'refuse'} | {x['top1'] if x['answered'] else 'refused'} | {'✓' if (x['hit3'] if x['doc'] else not x['answered']) else '✗'} |" for x in r["rows"])
    return head + rows

DOCS = {p.name: p for p in sorted((Path(__file__).parent / "data").glob("*.md"))}

def read_doc(name: str) -> str:
    """Return the full text of one sample document for the References tab."""
    p = DOCS.get(name)
    return p.read_text(encoding="utf-8") if p else "Document not found."

HOW = """### Architecture
```mermaid
flowchart LR
 D[Docs] --> C[Section chunking] --> E[MiniLM embeddings] --> F[(FAISS)]
 Q[Question] --> E2[Embed] --> F --> T{Score >= threshold?}
 T -- yes --> A[Cited passages] 
 T -- no --> R[Refuse]
```
**Stack:** sentence-transformers all-MiniLM-L6-v2 · FAISS · Gradio · optional Qwen2.5-1.5B (off by default).
**Chunking:** one chunk per heading (max 120 words), tagged with document and section/page.
**Cost:** $0 on free tier. Production hosting estimate: *to be stated by Feldspar with an explicit assumption.*"""

with gr.Blocks(title=CFG["brand_name"], css=f":root{{--accent:{CFG['accent_color']}}} mark{{background:{CFG['accent_color']}33}} button.primary{{background:var(--accent)!important}}") as demo:
    if CFG.get("logo_path") and os.path.exists(CFG["logo_path"]): gr.Image(CFG["logo_path"], height=60, show_label=False, interactive=False)
    gr.Markdown(f"# {CFG['brand_name']}\n{CFG['welcome_message']}")
    with gr.Tab("Chat"):
        q = gr.Textbox(label="Your question", placeholder="Ask something...")
        llm = gr.Checkbox(label="Write an answer with a small open model (slower, off by default)", value=False)
        go = gr.Button("Ask", variant="primary"); out = gr.Markdown()
        gr.Examples(CFG["examples"], inputs=q, outputs=out, fn=lambda x: answer(x, False), run_on_click=True)
        go.click(answer, [q, llm], out); q.submit(answer, [q, llm], out)
    with gr.Tab("Upload"):
        gr.Markdown("**Your file is not stored by this demo.** It is indexed for this session only (a temporary copy exists while the session runs). Please do not upload confidential documents to this public demo. Limit 5 MB / 30 pages (PDF, TXT, MD).")
        st = gr.State(None); f = gr.File(label="File", type="filepath"); msg = gr.Markdown()
        f.upload(index_upload, f, [st, msg]); uq = gr.Textbox(label="Question about your file"); uo = gr.Markdown()
        uq.submit(ask_upload, [uq, st, llm], uo)
    with gr.Tab("Evaluation"): gr.Markdown(eval_md())
    with gr.Tab("References"):
        gr.Markdown("The source documents this demo answers from. **Sample project with FICTIONAL data.**")
        first = next(iter(DOCS), None)
        pick = gr.Dropdown(list(DOCS), value=first, label="Document")
        view = gr.Markdown(read_doc(first) if first else "No documents found in data/.")
        pick.change(read_doc, pick, view)
        gr.File(value=[str(p) for p in DOCS.values()], file_count="multiple", label="Download", interactive=False)
    with gr.Tab("How it works"): gr.Markdown(HOW)

if __name__ == "__main__": demo.launch()
