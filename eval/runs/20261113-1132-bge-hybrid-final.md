# Evaluation results

- Run: 2026-11-13 11:32  |  label: `bge-hybrid-final`
- Model: `groq/openai/gpt-oss-120b`  |  top_k=5  |  min_score=0.3
- Questions scored: 39

| Metric | Score |
|---|---|
| Answer keywords hit (answerable qs) | 88% (29/33) |
| Citation from expected doc | 91% (30/33) |
| Expected doc retrieved in top-k | 97% (32/33) |
| Refusal behaviour correct | 97% (38/39) |
| Answerable questions wrongly refused | 1/33 |

## By question type

| Type | Refusal correct | Keywords hit |
|---|---|---|
| conflict_trap | 100% (2/2) | 100% (2/2) |
| date_trap | 100% (3/3) | 67% (2/3) |
| lookup | 96% (24/25) | 88% (22/25) |
| species_trap | 100% (3/3) | 100% (3/3) |
| unanswerable | 100% (6/6) | n/a |

## Failures

- **b08** (lookup; expected facts missing, cited wrong/no document): How many suspected cases and deaths had DRC reported when WHO declared the Bundibugyo outbreak a PHEIC?  
  Answer: The Democratic Republic of the Congo had reported **516 suspected cases and 131 suspected deaths** when the WHO Director‑General declared the Bundibugyo virus outbreak a Public Health Emergency of International Concern (PHEIC) [1][2].
- **b09** (date_trap; expected facts missing, cited wrong/no document): Is Bundibugyo virus disease still spreading in Uganda?  
  Answer: Yes, Bundibugyo virus disease continues to spread in Uganda, with confirmed cases and ongoing transmission reported through late June 2026 and still intense transmission noted in early August 2026【4】【1】.
- **c04** (lookup; refused but answerable): What is WHO's surveillance definition of a confirmed case of SARS-CoV-2 infection?  
  Answer: Not in these documents.
- **c08** (lookup; expected facts missing): What did WHO recommend countries do with COVID-19 vaccination after the PHEIC ended?  
  Answer: WHO said that when the COVID‑19 PHEIC is terminated, countries should keep using the vaccines that have already received Emergency Use Listing, with the same access mechanisms (including COVAX support) continuing throughout 2023, and should move those products from EUL to the normal pre‑qualificatio

_Automatic scores are a first pass. Check `manual_correct` in results.csv by hand._
