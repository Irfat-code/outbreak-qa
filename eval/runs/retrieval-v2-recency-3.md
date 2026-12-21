# Retrieval evaluation (no model calls)

Label: `v2-recency-3`  |  Embedding model: `BAAI/bge-small-en-v1.5`  |  chunk headers: True  |  chunk size: 220 words

Answerable questions with checkable keywords: 31

Share of questions where a passage containing the expected facts is in the top k:

| Method | top 5 | top 8 | top 10 |
|---|---|---|---|
| embeddings | 24/31 | 26/31 | 27/31 |
| bm25 | 27/31 | 27/31 | 27/31 |
| hybrid | 27/31 | 28/31 | 29/31 |
| hybrid+recency | 29/31 | 30/31 | 31/31 |

## Rank of first answer-bearing passage (blank = not in top 10)

| qid | embeddings | bm25 | hybrid | hybrid+recency | keywords |
|---|---|---|---|---|---|
| b01 | 2 | 1 | 1 | 1 | 15 May;INRB/Institut National |
| b02 | 4 | 2 | 3 | 3 | Rwampara;Mongbwalu;Bunia |
| b03 | 4 | 1 | 1 | 1 | 1048;267 |
| b04 | 2 | 1 | 1 | 1 | 25.5 |
| b05 | 1 | 1 | 1 | 1 | 2011;86 |
| b06 | 4 | 3 | 2 | 1 | 6100/6 100 |
| b07 | 9 |  |  | 1 | 48.4 |
| b08 | 5 | 3 | 3 | 3 | 246;80 |
| b09 |  |  |  | 2 | Uganda;42 days |
| b10 | 1 | 1 | 1 | 1 | 518;November |
| b11 |  | 2 | 5 | 5 | mpox;cholera;measles |
| b13 | 1 | 3 | 1 | 1 | Zaire |
| e01 | 1 | 1 | 1 | 1 | 2;21 |
| e02 | 1 | 4 | 1 | 1 | body fluids/bodily fluids/blood |
| e03 | 1 | 3 | 1 | 1 | mAb114/ansuvimab |
| e04 | 8 | 5 | 5 | 5 | fluid |
| n01 | 1 | 1 | 1 | 1 | 19;7 |
| n02 | 1 | 2 | 1 | 1 | Lagos;20 July/July 20 |
| n03 | 1 | 1 | 1 | 1 | 899 |
| n04 | 1 | 1 | 1 | 1 | 20 October/October 20/20th October/2014-10-20 |
| n05 | 1 | 1 | 1 | 1 | Port Harcourt;Enugu |
| n06 | 1 | 1 | 1 | 1 | 21/twice/double |
| c01 | 1 | 3 | 1 | 1 | 5 May 2023/May 5/4 May 2023/2023-05-05 |
| c02 | 1 | 1 | 1 | 1 | antibiotic |
| c03 |  | 4 | 4 | 4 | older |
| c04 | 2 |  | 6 | 6 | NAAT/nucleic acid;regardless of clinical |
| c05 | 1 | 1 | 1 | 1 | respirator/medical mask |
| c07 | 1 | 1 | 1 | 1 | 13.3 |
| c08 |  |  | 9 | 9 | life course/life-course |
| c09 | 6 | 4 | 3 | 3 | mild;severe |
| c10 | 1 | 1 | 1 | 1 | 89;82 |

_Keyword matching is approximate: a passage can contain the words without answering the question. Spot-check misses with scripts/find_text.py._
