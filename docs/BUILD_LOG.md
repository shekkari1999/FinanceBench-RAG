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

