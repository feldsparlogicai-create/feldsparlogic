# Production build: private document Q&A (RAG)

**Sample project with FICTIONAL data** (Northwind Logistics). Runs locally with no LLM API key and no paid services.

## Run locally
```bash
pip install -r requirements.txt
python eval.py        # re-runs the test questions, writes eval_results.json
python app.py         # http://127.0.0.1:7860
```

## How it works
Section-based chunking (one chunk per heading, max 120 words) -> MiniLM embeddings -> FAISS cosine search -> a score threshold (`threshold` in `config.yaml`) that triggers a refusal instead of a guess -> cited passages with a confidence label. An optional small open model (Qwen2.5-1.5B) can write a short answer; it is off by default.

## Re-brand for a client
Edit `config.yaml`: `brand_name`, `accent_color`, `logo_path`, `welcome_message`, `examples`. Restart.

## Measured results (from `eval_results.json`, produced by `eval.py`)
25 in-scope + 8 out-of-scope questions: Hit@1 100%, Hit@3 100%, refusal accuracy 87.5% (one out-of-scope question was answered instead of refused), false refusals 0%. Small test set written by the builder, so treat it as a demonstration, not a guarantee.

## Limits
- Scanned PDFs without a text layer are unsupported (pre-OCR with `ocrmypdf`).
- `threshold` must be re-tuned on each client's own documents and questions.
- Optional written answers are slow on small CPUs.

## Security notes (approach, not a certification)
- **Data residency:** in a client build, documents, index and logs live in the client's own cloud account; embeddings and generation run locally, with no third-party calls.
- **Access control (design):** SSO (OIDC) in front of the app, role-based document collections filtered at query time. *Not implemented in this demo.*
- **Logging (design):** structured logs of timestamp, question hash, top document IDs, score and refusal flag; raw questions optional and off by default; retention set by the client. *The demo logs nothing.*
- **Deployment:** from a tagged repo into the client's account (container or VM) using their credentials; no standing access is kept afterwards.
- **Uploads:** used only for the session and not kept by the app. Gradio holds a temporary copy while the session runs, so do not upload confidential files to a public demo.
