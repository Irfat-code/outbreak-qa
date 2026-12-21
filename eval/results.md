# Evaluation results

- Run: 2026-12-21 14:14  |  label: `v2-recency`  |  re-scored after the abbreviated-month fix
- Model: `groq/openai/gpt-oss-120b`  |  top_k=5  |  min_score=0.3  |  recency=on, 2 passages
- Questions scored: 39

| Metric | Score |
|---|---|
| Answer keywords hit (answerable qs) | 91% (30/33) |
| Citation from expected doc | 94% (31/33) |
| Expected doc retrieved in top-k | 100% (33/33) |
| Refusal behaviour correct | 97% (38/39) |
| Answerable questions wrongly refused | 1/33 |

## By question type

| Type | Refusal correct | Keywords hit |
|---|---|---|
| conflict_trap | 100% (2/2) | 100% (2/2) |
| date_trap | 100% (3/3) | 100% (3/3) |
| lookup | 96% (24/25) | 88% (22/25) |
| species_trap | 100% (3/3) | 100% (3/3) |
| unanswerable | 100% (6/6) | n/a |

## Failures

- **b08** (lookup; expected facts missing, cited wrong/no document): How many suspected cases and deaths had DRC reported when WHO declared the Bundibugyo outbreak a PHEIC?  
  Answer: The DRC had reported 516 suspected cases and 131 suspected deaths when the WHO Director‑General declared the Bundibugyo virus outbreak a Public Health Emergency of International Concern (PHEIC) [1][2].
- **c04** (lookup; refused but answerable): What is WHO's surveillance definition of a confirmed case of SARS-CoV-2 infection?  
  Answer: Not in these documents.
- **c08** (lookup; expected facts missing): What did WHO recommend countries do with COVID-19 vaccination after the PHEIC ended?  
  Answer: WHO advised that, even after the COVID‑19 PHEIC is terminated, countries should keep using COVID‑19 vaccines and diagnostics that have already received Emergency Use Listing, with manufacturers continuing production, and that COVAX will keep supplying funded doses throughout 2023 to support this tra

_Automatic scores are a first pass. Check `manual_correct` in results.csv by hand._
