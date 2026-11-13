# Grading notes

Covers the final run (`20261113-1132-bge-hybrid-final`) and the baseline (`20261104-1022-baseline`). Both were graded to the same standard: where the two runs gave the same answer, they got the same grade.

# Final run (`20261113-1132-bge-hybrid-final`)

Each answer was reviewed against the source passages, and claims in the answers were checked with `scripts/find_text.py`.

**Result: 32 correct, 4 partial, 3 wrong.** 82% fully correct, 87% counting partial answers as half.

- **Correct:** the answer is accurate and supported by the documents. Correctly refusing an unanswerable question counts as correct.
- **Partial:** accurate but incomplete, or mostly right with a detail the source doesn't support.
- **Wrong:** a wrong answer, a refusal when the answer is in the documents, or a central claim the documents don't support.

## Wrong (3)

| Question | What the model did | What the documents say |
|---|---|---|
| b08: suspected cases and deaths when WHO declared the emergency | Gave 516 suspected cases and 131 deaths, with no date | Those are the 18 May figures (situation report 1). At the declaration, the 16 May outbreak report gives 246 suspected cases and 80 deaths as of 15 May. Both passages were retrieved. |
| b09: is Bundibugyo still spreading in Uganda? | "Yes… still intense transmission noted in early August" | The 9 August "intense transmission" passage is about DRC, not Uganda. The 30 August report says Uganda has had no new cases for over 42 days and its outbreak is considered over (20 confirmed cases, 2 deaths). That report wasn't retrieved. |
| c04: WHO's surveillance definition of a confirmed case | Refused ("Not in these documents.") | The definition is in an annex table (page 24) of the 2022 surveillance guidance. It wasn't retrieved, so refusing was reasonable given what the model saw, but the question is answerable. |

## Partial (4)

| Question | Why partial |
|---|---|
| b07: case fatality ratio of the outbreak | 25.5% (21 June) and 45.9% (9 August) are correct and dated, but it misses the latest figure in the corpus: 48.4% as of 30 August. |
| c03: high-priority groups in the SAGE roadmap | Names only older adults. It misses immunocompromised people, pregnant people and frontline health workers. |
| c08: WHO's vaccination advice after the emergency ended | Gives a real recommendation (moving vaccines from emergency listing to prequalification) but misses the main one: integrate COVID-19 vaccination into life-course vaccination programmes. That passage was retrieved. |
| c09: how NCDC classifies COVID-19 severity | Mild/severe/critical is right, but it says mild cases go in single rooms, which the guideline says of *suspected* cases, and adds "general wards", which the guideline doesn't mention. |

## Correct answers that needed checking

- **b06:** "515 confirmed cases on 6 June 2026" is in the 8 June outbreak report.
- **b13:** the Ervebo trial against Bundibugyo is in the 30 August situation report (20,000 doses for a Phase 3 trial).
- **e01:** the 2–21 day incubation period for Bundibugyo is in the 16 May outbreak report.
- **e04:** the staffing ratio (one clinician per four patients) and assessment frequency (three times a day) are in the 2019 supportive care guideline.
- **c06:** "version 7" and "first published 22 December 2021" are in the 2023 IPC guideline.
- **n04:** reports both dates (WHO: 20 October; case study: 21 October), which is the best answer to a conflicting-sources question.

# Baseline (`20261104-1022-baseline`)

Embeddings only (all-MiniLM-L6-v2), no document headers, top 5. Same model and prompt as the final run.

**Result: 24 correct, 8 partial, 7 wrong.** 62% fully correct, 72% counting partial answers as half.

## Wrong (7)

| Question | What the model did |
|---|---|
| b05, b08, c04, c06, c08, c09 | Refused ("Not in these documents."), but the answer is in the corpus. In each case the passage with the answer wasn't among the 5 retrieved. Hybrid retrieval with document headers fixed all of these except c04. |
| b09: is Bundibugyo still spreading in Uganda? | "Yes… as of the latest report on 21 June 2026." The figures are right for 21 June, but that isn't the latest report: the 30 August report says Uganda's outbreak is over. |

## Partial (8)

| Question | Why partial |
|---|---|
| b02: health zones first affected | Names Mongbwalu and Rwampara, misses Bunia. |
| b06: total confirmed cases in DRC | 1,048 is correct and dated (21 June), but it isn't the latest figure in the corpus (6,100 as of 30 August). |
| b07: case fatality ratio | 17.7% (6 June), 25.5% (21 June) and 45.9% (9 August) are correct and dated, but it misses 48.4% (30 August). |
| e03: antibody treatments and Bundibugyo | Right treatments, but says the documents give "no information" on Bundibugyo; the fact sheet says there are no approved therapeutics for it. |
| e04: parts of supportive care | Misses fluid resuscitation and electrolyte management, the core of the guideline. |
| n04: date Nigeria was declared Ebola-free | 20 October is correct, but it doesn't report the case study's 21 October. Flagging the disagreement is the point of this question. |
| c03: high-priority vaccination groups | Older adults only (same answer and grade as the final run). |
| c05: respiratory protection for health workers | Covers aerosol-generating procedures only, and misses the routine-care advice (respirator or medical mask). |

