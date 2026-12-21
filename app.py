"""Streamlit demo: ask a question, get a cited answer or a refusal.

Run locally:   streamlit run app.py
Needs the built index (python -m src.ingest) and GROQ_API_KEY in .env,
or in Streamlit secrets when hosted.
"""
import csv
import os
import re
from pathlib import Path

import streamlit as st

# Hosted apps keep keys in Streamlit secrets; the pipeline reads them from the environment.
try:
    for key in ("GROQ_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY", "LLM_PROVIDER", "LLM_MODEL"):
        if key in st.secrets:
            os.environ.setdefault(key, str(st.secrets[key]))
except Exception:            # no secrets file: running locally with .env
    pass

from src.config import INDEX_DIR, LLM_MODEL, REFUSAL_TEXT, SOURCES_CSV  # noqa: E402

ROOT = Path(__file__).resolve().parent
FINAL_RUN = ROOT / "eval" / "runs" / "20261113-1132-bge-hybrid-final.csv"
# Each visitor gets this many live questions; repeated questions come from the cache.
MAX_QUESTIONS = int(os.getenv("MAX_QUESTIONS_PER_SESSION", "10"))

EXAMPLES = [
    ("b06", "What is the total number of confirmed Bundibugyo cases in DRC?"),
    ("b13", "Can the Ervebo (rVSV-ZEBOV) vaccine be used to prevent Bundibugyo virus disease?"),
    ("b12", "Is there a licensed vaccine for Bundibugyo virus disease?"),
    ("n04", "On what date was Nigeria declared free of Ebola transmission?"),
    ("e03", 'Which monoclonal antibody treatments does WHO recommend for Ebola, and do they work against Bundibugyo virus?'),
    ("u01", "How many Marburg virus cases were reported in Rwanda in 2024?"),
]

st.set_page_config(page_title="Outbreak Q&A", page_icon="🦠", layout="centered")


# --- data -----------------------------------------------------------------------
@st.cache_data
def load_sources() -> dict:
    from src.ingest import normalize_date
    with open(SOURCES_CSV, newline="", encoding="utf-8") as f:
        rows = {r["doc_id"]: r for r in csv.DictReader(f)}
    for r in rows.values():
        r["pub_date"] = normalize_date(r["pub_date"])
    return rows


@st.cache_data
def saved_answers() -> dict:
    """Answers from the final evaluation run, shown for the example questions without
    calling the model. Only answers graded fully correct by hand are used; any other
    example runs live."""
    if not FINAL_RUN.exists():
        return {}
    with open(FINAL_RUN, newline="", encoding="utf-8") as f:
        return {r["qid"]: r for r in csv.DictReader(f) if r.get("manual_correct") == "yes"}


@st.cache_resource(show_spinner="Loading the document index (first run downloads the embedding model)...")
def warm_up():
    from src.retrieve import _load_index
    _load_index()


@st.cache_data(show_spinner=False, max_entries=500)
def ask(question: str) -> dict:
    from src.answer import answer
    return answer(question)


def tidy(text: str) -> str:
    """gpt-oss writes citations as 【2】 or 【2†L1-L3】; show them as [2]."""
    text = re.sub(r"【\s*(\d+(?:\s*,\s*\d+)*)\s*(?:†[^】]*)?】", r"[\1]", text)
    return text.replace("\u202f", " ").replace("\u00a0", " ")


# --- layout -----------------------------------------------------------------------
sources = load_sources()
latest = max((r["pub_date"] for r in sources.values()
              if r["topic"] == "bundibugyo_2026" and r["pub_date"]), default="")

st.title("Outbreak Q&A")
st.write(f"Ask about the 2026 Bundibugyo Ebola outbreak (DRC and Uganda), Nigeria's 2014 Ebola "
         f"outbreak, or COVID-19. Answers come **only** from {len(sources)} WHO, Africa CDC and "
         f"NCDC documents, with citations. If the answer isn't in them, it says so.")
st.caption(f"Latest situation report in the collection: {latest}. "
           "A prototype for exploring retrieval-augmented generation, not a public-health tool.")

with st.sidebar:
    st.header("About")
    st.write("Hybrid retrieval (embeddings + BM25 keyword search) over 1,469 passages, "
             f"then `{LLM_MODEL}` answers from the top 5 passages with citations.")
    st.write("On a 39-question test set reviewed by hand: **82% fully correct**, "
             "6 of 6 unanswerable questions refused.")
    st.write("[Code, evaluation and write-up on GitHub](https://github.com/Irfat-code/outbreak-qa)")
    st.subheader("Documents")
    for r in sorted(sources.values(), key=lambda r: r["pub_date"] or "", reverse=True):
        st.markdown(f"- [{r['title']}]({r['page_url']}) — {r['publisher']}, {r['pub_date'] or 'n.d.'}")

if not (INDEX_DIR / "chunks.jsonl").exists():
    st.error("The document index isn't built yet. Run `python scripts/download.py` "
             "and `python -m src.ingest`, then restart the app.")
    st.stop()

st.session_state.setdefault("asked", 0)
st.session_state.setdefault("question", "")
st.session_state.setdefault("example", None)

st.write("**Try an example** (saved answers from the evaluation run, no API call):")
cols = st.columns(2)
for n, (qid, q) in enumerate(EXAMPLES):
    if cols[n % 2].button(q, key=f"ex-{qid}", use_container_width=True):
        st.session_state.example = qid
        st.session_state.question = q
        st.session_state.run_example_live = qid not in saved_answers()

with st.form("ask"):
    question = st.text_input("Or ask your own question", key="question",
                             placeholder="e.g. How many contacts were traced in Nigeria in 2014?")
    submitted = st.form_submit_button("Ask", type="primary")

if submitted:
    st.session_state.example = None
if st.session_state.pop("run_example_live", False):
    submitted, question = True, st.session_state.question
    st.session_state.example = None


# --- answer -----------------------------------------------------------------------
example = st.session_state.example
if example and example in saved_answers():
    row = saved_answers()[example]
    st.subheader("Answer")
    if row["refused"] == "True":
        st.info(REFUSAL_TEXT)
    else:
        st.markdown(tidy(row["answer"]))
        docs = [d for d in row["cited_docs"].split("|") if d]
        st.markdown("**Cited documents**")
        for d in dict.fromkeys(docs):
            s = sources.get(d, {})
            st.markdown(f"- [{s.get('title', d)}]({s.get('page_url', '')}) — "
                        f"{s.get('publisher', '')}, {s.get('pub_date') or 'n.d.'}")
    st.caption("Saved answer from the final evaluation run (13 Nov 2026). "
               "Ask it in the box above to run it live.")

elif submitted and question.strip():
    q = question.strip()
    if st.session_state.asked >= MAX_QUESTIONS:
        st.warning(f"This demo allows {MAX_QUESTIONS} live questions per visit to stay within "
                   "the free model quota. The examples above still work.")
        st.stop()
    warm_up()
    try:
        with st.spinner("Searching the documents and writing an answer..."):
            result = ask(q)
    except Exception as e:                  # quota, network, missing key
        name = type(e).__name__
        if name == "QuotaExhausted":
            st.error("The free model quota for today is used up. Try the examples, or come back tomorrow.")
        elif isinstance(e, KeyError):
            st.error("No API key configured. Add GROQ_API_KEY to .env (or Streamlit secrets).")
        else:
            st.error(f"Something went wrong ({name}). Please try again.")
        st.stop()
    st.session_state.asked += 1

    st.subheader("Answer")
    if result["refused"]:
        st.info(REFUSAL_TEXT)
        why = ("No passage was close enough to the question, so the model wasn't called."
               if result["refusal_stage"] == "retrieval"
               else "The model read the closest passages and found no answer in them.")
        st.caption(why)
    else:
        st.markdown(tidy(result["answer"]))
        if result["citations"]:
            st.markdown("**Sources** (numbered as in the answer's citations below)")
            nums = sorted({int(n) for g in re.findall(r"[\[【]\s*([\d,\s]+)", result["answer"])
                           for n in re.findall(r"\d+", g)})
            for n in nums:
                if 1 <= n <= len(result["retrieved"]):
                    c = result["retrieved"][n - 1]
                    src = sources.get(c["doc_id"], {})
                    tag = " · **latest report**" if c.get("latest_report") else ""
                    link = src.get("page_url")
                    title = f"[{c['title']}]({link})" if link else c["title"]
                    st.markdown(f"[{n}] {title} — {c['publisher']}, "
                                f"{c.get('pub_date') or 'n.d.'}, p.{c['page']}{tag}")

    with st.expander("The 5 passages the model was given"):
        for n, c in enumerate(result["retrieved"], 1):
            tag = " · latest report" if c.get("latest_report") else ""
            st.markdown(f"**[{n}] {c['title']}** ({c['publisher']}, {c.get('pub_date') or 'n.d.'}, "
                        f"p.{c['page']}){tag} · similarity {c['score']:.2f}")
            st.write(c["text"])
    st.caption(f"Live questions used this visit: {st.session_state.asked} of {MAX_QUESTIONS}.")
