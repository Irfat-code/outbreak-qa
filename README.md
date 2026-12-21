# Outbreak Q&A: a cited, tested RAG prototype for public-health documents

Ask a question about the 2026 Bundibugyo Ebola outbreak (DRC and Uganda), Nigeria's 2014 Ebola outbreak, or COVID-19. The tool answers **only** from 17 documents (from WHO, Africa CDC, NCDC and one journal article), cites the passages it used with their publication dates, and replies *"Not in these documents."* when the answer isn't there.

**Results on a 39-question test set (final setup):**

- **82%** of answers fully correct when reviewed against the source documents (87% counting partly correct answers as half), up from 62% (72%) in the baseline
- **6 of 6** unanswerable questions correctly refused
- **1 of 33** answerable questions wrongly refused, down from 6 in the baseline, after fixing retrieval

**Example answers** (from the final evaluation run, spacing tidied):

> **Q:** What is the total number of confirmed Bundibugyo cases in DRC?
> **A:** The most recent report lists 6 100 laboratory‑confirmed Bundibugyo virus disease cases in the Democratic Republic of the Congo (as of 30 August 2026)【2】. Earlier reports gave lower totals (e.g., 1 048 confirmed cases on 21 June 2026【4】 and 515 confirmed cases on 6 June 2026【5】), showing the outbreak's growth over time.
> *Cited: WHO AFRO situation reports (30 Aug and 21 June 2026); WHO Disease Outbreak News (8 June 2026)*

> **Q:** On what date was Nigeria declared free of Ebola transmission?
> **A:** Nigeria was declared free of Ebola transmission on 20 October 2014, when WHO announced that the 42‑day period with no new cases had been reached【1】. A separate source notes that Nigeria was certified Ebola‑free on 21 October 2014【4】.
> *Cited: WHO statement (20 Oct 2014); contact-tracing case study (Pan African Medical Journal, 2017)*

> **Q:** How many Marburg virus cases were reported in Rwanda in 2024?
> **A:** Not in these documents.

(The model writes citations as `【n】` rather than `[n]`; the scorer accepts both forms.)

## Why this is hard

Outbreak documents are a bad fit for a naive chatbot:

- **Figures change week to week.** "How many cases?" has a different answer in every situation report, so an answer must say which date its number refers to.
- **Virus species get confused.** Ebola virus (Zaire), Sudan virus and Bundibugyo virus are different diseases for vaccines and treatment. Licensed vaccines and antibody treatments exist only for Ebola virus, so a fact about one species must not be applied to another.
- **Sources disagree.** WHO dates Nigeria's Ebola-free declaration to 20 October 2014, while a field-epidemiology case study says 21 October.
- **Some questions have no answer in the documents**, and the right behaviour is to say so.

## How it works

```
sources.csv → download.py → data/raw/ → ingest.py: parse, chunk, add document header, embed (local)
                                                           ↓
question → hybrid retrieval: embeddings + BM25 keyword search, merged with reciprocal rank fusion
                                                           ↓
            best embedding score below threshold? → refuse without calling the model
                                                           ↓
            answer.py: 5 numbered passages + rules → llm.py → answer with [n] citations, or a refusal
```

- **Retrieval:** hybrid search over 1,469 chunks of about 220 words each. Embeddings (`BAAI/bge-small-en-v1.5` via fastembed, run locally) find passages that mean the same as the question. BM25 finds exact terms such as case counts, laboratory names and dates. The two rankings are merged with reciprocal rank fusion, and the top 5 passages go to the model.
- **Document headers:** each chunk is searched together with its document's title and publisher, so a question naming its source ("Nigeria's NCDC guideline") can find a passage that doesn't name it. The model sees only the passage text.
- **Generation:** `openai/gpt-oss-120b` on Groq, temperature 0, low reasoning effort. All model calls go through one wrapper (`src/llm.py`), so the provider is a configuration setting.
- **Rules given to the model:** use only the passages, cite every claim, refuse when the answer isn't there, give the date for any figure, keep virus species apart, and report disagreements between sources.
- **Two refusal layers:** a retrieval-score threshold blocks off-topic questions before any model call, and the model refuses when the retrieved passages don't contain the answer. In practice the second layer does most of the work: a question about Marburg virus scores close to the Ebola documents, so only the model can tell that the answer isn't there.
- **Metadata on every chunk:** document, publisher, publication date (normalised to YYYY-MM-DD) and page.

## Corpus

17 public documents, listed with links and dates in [`data/sources.csv`](data/sources.csv). The documents themselves are not committed. The search index in `data/index/` is, so the hosted demo can run without downloading them; it contains their text split into passages. Copyright stays with each publisher (WHO publications are licensed CC BY-NC-SA 3.0 IGO), and every passage the app shows is credited to its document with a link.

| Topic | Documents |
|---|---|
| Bundibugyo outbreak, 2026 | 2 WHO Disease Outbreak News reports (May, June); 4 WHO AFRO situation reports (18 May, 21 June, 9 Aug, 30 Aug); Africa CDC–WHO continental response plan |
| Ebola, general | WHO Ebola disease fact sheet; WHO optimized supportive care guideline (2019) |
| Nigeria, 2014 | WHO statement declaring the outbreak over; contact-tracing case study (Pan African Medical Journal, 2017) |
| COVID-19 | WHO clinical management guideline (2025); WHO infection prevention and control guideline (2023); WHO SAGE vaccine roadmap (2023); WHO surveillance guidance (2022); NCDC clinical management guideline (2020); WHO statement ending the emergency (2023) |

## Evaluation

The test set ([`eval/questions.csv`](eval/questions.csv)) has 39 questions:

| Type | Count | What it tests |
|---|---|---|
| Lookup | 25 | A fact stated in one document |
| Date trap | 3 | Figures that change over time; the answer must say which date a number refers to |
| Species trap | 3 | Vaccines and treatments for Ebola virus must not be applied to Bundibugyo |
| Conflicting sources | 2 | Sources that disagree; the best answer reports both |
| Unanswerable | 6 | Facts not in the documents; the answer must be "Not in these documents." |

Expected answers were written from the documents and checked with `scripts/find_text.py`. One turned out to be wrong (see "A case where the test was wrong" below). Each run is scored automatically (expected facts present, an expected document cited, correct refusal behaviour), and both the baseline and final runs were also reviewed by hand against the source passages with `eval/grade.py`. Every run is saved in [`eval/runs/`](eval/runs) with its settings.

### Results

| Metric | Baseline | Final |
|---|---|---|
| Answer contains the expected facts (automatic) | 73% (24/33) | 88% (29/33) |
| Cites an expected document | 76% (25/33) | 91% (30/33) |
| Answerable questions wrongly refused | 6/33 | 1/33 |
| Unanswerable questions correctly refused | 6/6 | 6/6 |
| **Manually reviewed against the sources** | 24 correct, 8 partial, 7 wrong: 62% (72% with partial as half) | **32 correct, 4 partial, 3 wrong: 82% (87% with partial as half)** |

Automatic scores cover the 33 answerable questions; the manual review covers all 39, including the 6 unanswerable ones.

Baseline: embeddings only (all-MiniLM-L6-v2), no document headers, top 5. Final: hybrid retrieval with bge-small-en-v1.5 and document headers, top 5. The model and prompt were the same in both. Full reports: [`baseline`](eval/runs/20261104-1022-baseline.md), [`final`](eval/runs/20261113-1132-bge-hybrid-final.md), and the [grading notes](eval/runs/final-grading-notes.md) explaining every answer graded below correct in both runs. Both runs were graded to the same standard: where they gave the same answer, they got the same grade.

### What I changed, and why

The baseline never made up an answer to an unanswerable question, but it refused 6 questions whose answers were in the documents. In each case the passage with the answer wasn't among the 5 retrieved, so these were **retrieval failures, not model failures**.

Retrieval can be measured without calling the model, so I built a retrieval-only test ([`eval/retrieval_eval.py`](eval/retrieval_eval.py)). For each answerable question, it checks whether a passage containing the expected facts is in the top *k*. It uses no API calls, so I could compare setups freely. Results for the 27 questions whose facts can be checked this way, using hybrid retrieval:

| Setup | Top 5 | Top 8 | Top 10 |
|---|---|---|---|
| MiniLM embeddings, no headers | 23/27 | 24/27 | 26/27 |
| MiniLM + document headers | 25/27 | 26/27 | 26/27 |
| **bge-small + document headers (final)** | **26/27** | **26/27** | **27/27** |

- **Document headers made the biggest difference.** Questions often name their source, but the passage rarely does. With headers, the NCDC severity passage went from not retrieved at all to rank 3.
- **bge-small-en-v1.5 replaced all-MiniLM-L6-v2.** MiniLM reads only the first 256 tokens of a chunk, and the chunks are about 300 tokens, so the end of every chunk was never embedded. bge-small reads up to 512 tokens. The measured gain is one question, which is within noise for 27 questions, so the main reason for the switch is that whole chunks now get embedded.
- **Hybrid rather than keyword search alone.** BM25 on its own also reached 26/27 at top 5, partly because the test questions reuse the documents' terms. Embeddings did better on paraphrased questions (rank 1 vs 4 for "How does Ebola spread from person to person?"), so hybrid should hold up better with real users' wording.
- **5 passages, not 8.** Going to 8 added nothing for the final setup and would add about 900 tokens to every call (each question currently uses about 1,700).

The keyword check in the retrieval test can be fooled. For the COVID confirmed-case definition, it counted a hit because a page-1 passage mentions "NAAT" in passing, while the actual definition, in an annex table on page 24, was never retrieved.

### Where it still fails

The 7 answers graded below fully correct fall into three groups:

1. **Using the wrong date's figures (3).**
   - Asked whether Bundibugyo is still spreading in Uganda, the model said yes, citing "intense transmission" from the 9 August report. That passage is about DRC, not Uganda, and the 30 August report says Uganda's outbreak is over (no new cases for over 42 days). The newest report wasn't retrieved.
   - Asked for case numbers at the emergency declaration (15–16 May), it gave the 18 May figures (516 suspected cases) without their date. The 15 May figures (246 cases) were also in the retrieved passages.
   - Asked for the case fatality ratio, it gave correctly dated figures for June and August but missed the latest one (48.4% on 30 August).
2. **Misreading or under-using a retrieved passage (3).** The NCDC answer put mild cases in single rooms, but the guideline says that's for *suspected* cases, and it added "general wards", which the guideline doesn't mention. Two other answers were incomplete: one listed only older adults as a high-priority vaccination group, and one gave a secondary recommendation instead of the main one.
3. **Retrieval miss (1).** The COVID confirmed-case definition sits in an annex table that wasn't retrieved, so the model refused. The refusal was reasonable given what it was shown, but the question counts as wrongly refused because the answer is in the corpus.

Possible next steps: favour the most recent report when a question asks about current status, and retrieve tables and annexes better.

**A case where the test was wrong, not the model.** Asked whether Ervebo can prevent Bundibugyo, the model said it is licensed only for Zaire ebolavirus but that 20,000 doses had been allocated for a Phase 3 trial against Bundibugyo. My expected answer came from the WHO fact sheet, so I first suspected a hallucination. Searching the documents showed the claim is in the 30 August situation report, so I corrected the expected answer. Expected answers have to be checked against the whole corpus, not just the document I had in mind.

**Scoring honesty.** The first scoring run under-counted the model. gpt-oss writes citations as `【2】` rather than `[2]`, and writes numbers like `1,048` with non-breaking spaces, so correct answers were marked wrong. I fixed the scorer, not the answers, and all numbers above use the corrected scorer.

## Engineering notes

- **Changing provider.** I started on Google Gemini's free tier, but it allowed only 20 requests a day for the model I used, too few for repeated evaluation, and the API reported a different model version from the one I had requested. I moved to `openai/gpt-oss-120b` on Groq by changing configuration only.
- **Working within a token budget.** Groq's free tier allows 200,000 tokens a day for this model, about 115 questions at roughly 1,700 tokens each. The evaluation saves after every question, resumes after quota or network errors (`--resume`), re-scores saved answers without calling the model (`--rescore`), and can run a subset of questions (`--only`). Retrieval experiments use no model calls at all.
- **A locked-down laptop.** Windows Application Control blocked PyTorch's DLLs, so I replaced sentence-transformers with fastembed (ONNX Runtime) rather than weakening the machine's security. A pure-Python BM25 backend is available as a fallback.
- **Dates.** Editing `sources.csv` in Excel silently turned ISO dates into local `30/08/2026` dates, where `04/06/2026` is ambiguous. Ingest now normalises every publication date to YYYY-MM-DD.

## Run it

Requires Python 3.10 or later and a free Groq API key from [console.groq.com](https://console.groq.com). Developed and tested on Python 3.14 on Windows.

```bash
python -m venv .venv
.venv\Scripts\activate              # macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
copy .env.example .env              # macOS/Linux: cp .env.example .env, then add your Groq key
python -m pytest                    # offline tests, no key needed
python scripts/check_llm.py         # confirms the key and model work
python scripts/download.py          # fetches the documents into data/raw/
python -m src.ingest                # parses, chunks and embeds them
python -m src.answer "How many people died in Nigeria's 2014 Ebola outbreak according to WHO?"
python -m eval.retrieval_eval       # retrieval-only evaluation, no API calls
python -m eval.run_eval --label my-run
streamlit run app.py                # the demo app, opens in your browser
```

To host the demo on [Streamlit Community Cloud](https://share.streamlit.io): sign in with GitHub, create an app from this repository with `app.py` as the main file, choose Python 3.12 under Advanced settings, and add `GROQ_API_KEY = "your-key"` in the Secrets box. The index is in the repository, so nothing else needs uploading.

The demo shows each answer with numbered sources and the 5 passages the model was given. Example questions show saved answers from the evaluation run (only ones graded correct), so they cost no API calls. Live questions are capped at 10 per visit (`MAX_QUESTIONS_PER_SESSION`) and repeated questions are cached, to stay within the free model quota.

WHO's document server (iris.who.int) blocks scripted downloads, so `download.py` lists any documents it couldn't fetch. Download those in a browser and save them in `data/raw/` named after their `doc_id` (for example `covid_ipc.pdf`).

## Repository layout

```
data/sources.csv           documents, publishers, dates and links
scripts/                   download, API checks, find_text.py (search the indexed documents)
src/ingest.py              parse, clean, chunk, embed
src/retrieve.py            embeddings, BM25 and hybrid retrieval
src/answer.py              prompt rules, citations, refusals
src/llm.py                 one wrapper for all model providers
app.py                     Streamlit demo
eval/questions.csv         the 39-question test set
eval/run_eval.py           end-to-end evaluation
eval/retrieval_eval.py     retrieval-only evaluation
eval/grade.py              manual grading
eval/runs/                 saved results of every run
tests/                     offline tests
```

## Limitations

This is a prototype, not a clinical or public-health tool. It knows only what is in 17 documents, those documents go out of date, and the latest situation report in the corpus is from 30 August 2026. The test set has 39 questions, so differences of one or two questions between setups are within noise. The automatic scores are approximate, and the manual review was done by the author.
