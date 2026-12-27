# Questions you can ask a company

104 everyday questions for any of the 2,355 made-up companies in `master/`. Each answer is in the company's own voice and uses
only that company's file. When the file does not hold it, the answer is "We don't have that written down."
Standard Python only, no internet. Run from the repo root:

    python questions/ask.py abrego-garage-doors                                  # every question
    python questions/ask.py abrego-garage-doors --question "what is your email"  # one question, your own words
    python questions/ask.py --all                                                # rebuild results.csv

Company ids are in `master/companies.csv`. Matching is by shared words, so very different wording may miss; you then see the
closest questions. `questions.csv` lists each question, its topic and other wordings. `results.csv` counts who can answer.
73 questions can be answered by every company.

## What many companies cannot answer

"Detailed" means the 355 profiles from `companies/`; "gpt-v2" means the 2,000 whose ids start `co-`.

| Question | Detailed (of 355) | gpt-v2 (of 2,000) |
|---|---|---|
| Opening hours; social media pages | 0 | 0 |
| Warranty; most profitable work | 4; 5 | 0 |
| Languages; plans; how you find workers | 8; 10; 18 | 0 |
| Complaints; competitors; who takes over | 20; 22; 25 | 0 |
| How this year is going; union; safety record | 34; 48; 60 | 0 |
| Who runs the office, operations or sales | 57; 166; 71 | 0 |
| Taxes | 91 | 0 |
| What has gone wrong | 60 | 525 |
| Quality check; how busy you are | 10; 7 | all |
| What you charge | 37 | all (an average price per unit) |
| How much you produce; how much is past due | 0 | all |
| Who makes your machines | all | 0 |
| Who handles the books; bookkeeping software | 216; 220 | 659; 62 |

The two kinds fail differently. Detailed profiles have rich, hand-written answers, but only to what was asked of that company.
gpt-v2 profiles have even numbers for everyone, but little story: history is mostly yearly sales, and pay and jobs use
official job titles. Answers taken from a company's earlier interview can be a little off the exact question.
