# Financial Controls

Initial development budget: **$750 over approximately 90 days.**

## Spending Ceilings (not targets)

| Category | Ceiling |
|---|---:|
| AI APIs | $250 |
| Coding tools | $60 |
| Database and hosting | $60 |
| Document storage | $20 |
| OCR and processing | $40 |
| Contingency | $120 |
| Unallocated reserve | $200 |
| **Total** | **$750** |

## Rules for all agents and automated workflows

- Do not change API spending limits, purchase credits, or enable auto-reload on any provider account.
- Do not trigger AI API calls for batch processing without an explicit instruction.
- Record the model, estimated token count, and estimated cost for each AI API task in the task log.
- Use the cheapest model that can do the job correctly. Reserve stronger reasoning models for conflicting evidence and complex navigational analysis.
- Do not send the same material to multiple expensive models without a documented validation purpose.

## Provider setup checklist

Before any API key is used in an automated workflow:

- [ ] Separate API key created for this project (not shared with other projects)
- [ ] Provider-side hard spending limit set
- [ ] Automatic credit reload disabled
- [ ] Budget alert configured (notify at 50% and 80% of category ceiling)
- [ ] Key stored in environment variable only — never in source code or committed files

## Actual expenditure log

| Date | Provider | Task | Model | Est. tokens | Est. cost |
|---|---|---|---|---|---|
| — | — | — | — | — | — |

Update this table after each significant AI API task.
