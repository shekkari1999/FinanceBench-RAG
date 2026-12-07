Dec 4th: 

Why am i doing this? 

It's a systematic study on how much benefit agentic provides over long context and basic RAG and other ablations.

Dec 5th 

1. checked the jsonl and found out there are 150 questions and 3      different question types.
question_type: metrics-generated
    Meaning: Built from standard financial metrics. You
             pull numbers from the statements and often
             calculate.
    Typical example: "What is the FY2018 capital
    expenditure for 3M?"
question_type: Domain-relevant: 
    Meaning: General analyst questions you could ask
    about almost any company. They often need a
    judgment.
    Typical example: "Does the company have a healthy
    liquidity profile?"
question_type: novel-generated (50)
    Meaning: Written for one specific company and filing.
    More varied.
    Typical example: "Which segment dragged down overall
    growth?"
2. Also checked there are 32 distinct companies

3. we need to split dev and test such that the representation is maintained.

Observed No broken PDFs
I learnt a bit about makefile as well.

There is some logging that needs to be done

## Dec 5-6: Docling parse of all 84 filings

Setup: Docling 2.156.0, default settings (OCR on, table structure on, device auto = MPS). Same for all 84 documents.
Deviation from plan: plan said OCR off. OCR on vs off on 3M_2018 (pages 1-101) was 66.4 s vs 70.5 s, so kept on.
Output: data/parsed/docling/<doc>/{doc.json, page_<n>.md, done}, 1-based pages. Log: parse.log (git-ignored).
Result: 84/84 parsed, 0 FAILED. About 0.63 s/page (3M_2018: 160 pages, 100 s). Full run about 2 h.

Observations (parse warnings, from parse.log):
- 31 of 84 documents had "cells dropped from a table" (MatchingPostProcessor). The warning has no page number.
  Worst: GENERALMILLS_2022 (5), PFIZER_2021 (4), CORNING_2020 (4).
- 8 tables were discarded and kept as one text cell (row/column layout lost). 0 of them are dev gold pages.
- 66 "RapidOCR returned empty result" warnings. Probably harmless (no text in image regions).

Observations (do parse losses hit dev gold pages? learn/overlap_2.py):
- Compared numbers in gold evidence_text against page_<n>.md for all dev evidence items.
- 136 evidence items: 115 exact, 21 with 1 missing number (one item has 2).
- The missing numbers are printed page numbers (Docling strips page headers/footers) and "December 31," date
  tokens split differently by my regex. Confirmed by reading 3 items; the rest are consistent with it.
- Conclusion: no measured parse loss on dev gold pages.

Known limitations:
- Test split not checked, to keep it unseen. Its gold pages could hit the collapsed tables or dropped cells.
- The check only tests that numbers are present, not row/column alignment. Still to do: 10-page table spot-check.
- Dropped-cell warnings can't be tied to pages without re-parsing page by page (find_drop.py, not done).
