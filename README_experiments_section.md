## Evaluation

The test set (`eval/questions.csv`) has 39 questions in five types:

| Type | Count | What it tests |
|---|---|---|
| Lookup | 25 | A fact stated in one document |
| Date trap | 3 | Figures that change week to week; the answer must say which date a number refers to |
| Species trap | 3 | Vaccines and treatments approved for Ebola virus (Zaire) must not be applied to Bundibugyo |
| Conflicting sources | 2 | Sources that disagree (e.g. Nigeria declared Ebola-free on 20 October per WHO, 21 October per a field-epidemiology case study) |
| Unanswerable | 6 | Facts not in the corpus; the correct answer is "Not in these documents." |

Every expected answer was checked against the indexed documents with `scripts/find_text.py` before being used.

Each run is scored automatically (expected facts present, correct document cited, correct refusal) and then graded by hand (`eval/grade.py`). Every run is saved under `eval/runs/` with its settings.

### Baseline (embeddings only, 5 passages)

| Metric | Score |
|---|---|
| Answer contains the expected facts (automatic) | 73% (24/33) |
| Cites an expected document | 76% (25/33) |
| Unanswerable questions correctly refused | 100% (6/6) |
| Answerable questions wrongly refused | 6/33 |
| Hand-checked accuracy | _TBD_ |

The system never invented an answer to an unanswerable question, but it refused six questions whose answers were in the corpus. In every one of those cases, the passage containing the answer was not among the five retrieved, so these were **retrieval failures, not model failures**.

A note on scoring honesty: the first scoring run under-counted the model. gpt-oss writes citations as `【2】` rather than `[2]`, and writes numbers as `1,048` with non-breaking spaces, so correct answers were marked wrong. I fixed the scorer, not the answers, and the table above uses the corrected scorer.

### Retrieval experiments (no model calls)

Because the failures were retrieval failures, I tested retrieval on its own with `eval/retrieval_eval.py`. For each answerable question, it checks whether a passage containing the expected facts is in the top *k*. This uses no API calls, so I could compare setups freely.

Share of 27 checkable questions with an answer-bearing passage in the top *k*, using hybrid retrieval (embeddings + BM25 keyword search, merged with reciprocal rank fusion):

| Setup | Top 5 | Top 8 | Top 10 |
|---|---|---|---|
| MiniLM embeddings, no headers (baseline) | 23/27 | 24/27 | 26/27 |
| MiniLM + document headers | 25/27 | 26/27 | 26/27 |
| **bge-small embeddings + document headers** | **26/27** | **26/27** | **27/27** |

What I changed and why:

- **Document headers.** Each chunk is searched together with its document's title and publisher (the model still sees only the passage text). Questions often name their source ("Nigeria's NCDC clinical management guideline"), but the passage itself rarely does. With headers, the NCDC severity passage went from not being retrieved at all to rank 3.
- **bge-small-en-v1.5 instead of all-MiniLM-L6-v2.** MiniLM reads only the first 256 tokens of a chunk, and my chunks are about 300 tokens, so the end of every chunk was never embedded. bge-small reads up to 512 tokens. On this test set the gain is one question, which is within noise for 27 questions, so the main reason for the switch is that the whole chunk now gets embedded.
- **Hybrid instead of keyword search alone.** BM25 on its own also reached 26/27, partly because my questions reuse the documents' terms. Embeddings did better on paraphrased questions (e.g. "How does Ebola spread from person to person?", rank 1 vs 4), so hybrid should hold up better with real users' wording.
- **5 passages, not 8 or 10.** Going to 8 added nothing for this setup, and every extra passage adds about 300 tokens to every call.

**Known retrieval failure:** "What did WHO recommend countries do with COVID-19 vaccination after the PHEIC ended?" The answer is in the short WHO Emergency Committee statement, but the question's general wording matches hundreds of passages in the 65-chunk vaccine guideline first. Even the best setup ranks it 9th.

### Results after the retrieval changes

_TBD: full run with hybrid + bge-small + headers, top 5._

### Where it fails

_TBD after hand-grading: e.g. undated "current" claims (b09), incomplete lists (b02, c03)._

**A case where the test was wrong, not the model.** For "Can Ervebo be used to prevent Bundibugyo virus disease?", the model said Ervebo is licensed only for Zaire ebolavirus but that 20,000 doses had been allocated for a Phase 3 trial against Bundibugyo. I first suspected a hallucination, because my expected answer came from the WHO fact sheet. Searching the corpus showed the claim is in the 30 August 2026 situation report. I corrected the expected answer. Expected answers need checking against the whole corpus, not just the document I had in mind.

## Engineering notes

- **Provider swap.** I started on Google Gemini's free tier, but it allows only 20 requests a day for this model, too few for repeated evaluation, and the API reported a different model version from the one requested. I moved to `openai/gpt-oss-120b` on Groq by changing configuration only, since all model calls go through one wrapper (`src/llm.py`).
- **Token budget.** Groq's free tier allows 200,000 tokens a day for this model, about 115 calls. The evaluation saves after every question, resumes after quota or network errors (`--resume`), can re-score saved answers without calling the model (`--rescore`), and can run a subset (`--only`). Retrieval experiments use no model calls at all.
- **Dates.** Editing `sources.csv` in Excel silently turned ISO dates into local `30/08/2026` dates, where `04/06/2026` is ambiguous. Ingest now normalises every publication date to ISO format (YYYY-MM-DD).
- **Locked-down laptop.** Windows Application Control blocked PyTorch's DLLs, so I replaced sentence-transformers with fastembed (ONNX Runtime) rather than weakening the machine's security. A pure-Python BM25 backend is available as a fallback.
