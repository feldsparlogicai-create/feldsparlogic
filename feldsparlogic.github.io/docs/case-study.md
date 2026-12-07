# Sample case study: private policy assistant for a logistics company

> **Sample project with fictional data.** Northwind Logistics is invented. No real client is described.

## The scenario
A mid-sized logistics company's staff and customer-service team repeatedly ask the same questions about HR rules, returns, and IT security, and answers are scattered across three documents.

## What we built
A private assistant that answers only from those documents, shows the exact passage it used, labels its confidence, and says "I couldn't find this in the provided documents" when it has no good match.

## Approach
- One chunk per document heading, so every citation points to a meaningful section.
- MiniLM embeddings with cosine search; a score threshold of 0.30 decides answer vs refusal.
- Runs on a CPU with no external API, so documents never leave the client's environment.
- White-label config (name, colour, logo, welcome text, example questions).

## Measured results (Python build, `production-build/eval.py`)
| Metric | Result |
|---|---|
| In-scope questions | 25 |
| Correct section ranked first (Hit@1) | 100% |
| Correct section in top 3 (Hit@3) | 100% |
| Out-of-scope questions correctly refused | 87.5% (7 of 8) |
| In-scope questions wrongly refused | 0% |
| Average retrieval latency | about 9 ms on a development machine |

**Known miss:** "What is Northwind's stock price?" was answered instead of refused (score 0.39, above the 0.30 threshold). A real deployment would tune the threshold on the client's own questions and add a stricter check for company-name queries.

## Honest limitations
- The 33 test questions were written by the builder, not an independent party, and the documents are short.
- Real documents are longer and messier; accuracy would need re-measuring on the client's data.
- Answers are extractive passages rather than free-written replies unless the optional model is enabled.

## Typical delivery
Fixed-scope build, acceptance tests agreed in writing, staging environment for the client to test, deployment into the client's own cloud, documentation, and 30 days of bug fixes.
