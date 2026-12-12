# Results

Refusals count as not correct. "Judge only" uses the LLM judge for numeric answers too.

| Run | Correct (95% CI) | Judge only | Refused | Cost / question | Median latency |
|---|---|---|---|---|---|
| closed_book | 56.7% (49%-65%) | 58.7% | 38 | $0.0029 | 3.6s |
| full_context | 77.3% (71%-83%) | 82.0% | 6 | $0.2437 | 5.6s |
| rag | 75.3% (68%-82%) | 81.3% | 9 | $0.0252 | 5.4s |
| rag_top10 | 68.7% (61%-76%) | 74.0% | 16 | $0.0128 | 6.1s |

## Accuracy by question type and split

| Run | domain-relevant | metrics-generated | novel-generated | dev | test |
|---|---|---|---|---|---|
| closed_book | 74.0% | 48.0% | 48.0% | 55.2% | 60.0% |
| full_context | 74.0% | 82.0% | 76.0% | 75.2% | 82.2% |
| rag | 76.0% | 78.0% | 72.0% | 72.4% | 82.2% |
| rag_top10 | 68.0% | 68.0% | 70.0% | 64.8% | 77.8% |

## Retrieval (share of gold pages found in the top k chunks)

| Run | Recall@10 | Recall@30 |
|---|---|---|
| rag | 0.89 | 0.96 |
| rag_top10 | 0.89 | 0.96 |
