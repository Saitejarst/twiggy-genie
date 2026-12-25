
## Evaluation Results

Twiggy Genie includes an automated evaluation runner
that tests 40 sample user intents.

### Results

| Metric | Result |
|---|---:|
| Total intents | 40 |
| Passed | 39 |
| Failed | 0 |
| Limited by catalogue | 1 |
| Errors | 0 |
| Success rate | 97.5% |
| Constraint violations | 0 |
| Total MCP tool calls | 792 |
| Average tool calls | 19.8 |
| Average latency | 1.071 seconds |
| Model API cost | $0 |

### Evaluation Notes

Intent 34 was classified as LIMITED_CATALOGUE
because no matching vegetarian, allergen-safe dish
under ₹150 was available in the Hyderabad dataset.

Some conversational checks, including clarification
and high-value confirmation, are marked NOT_TESTED
by the automated MCP evaluation.

### Run Evaluations

```powershell
.\.venv\Scripts\python.exe evals\run_evals.py
```

The detailed results are saved in:
`evals/evaluation_results.json`
