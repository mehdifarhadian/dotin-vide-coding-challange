# Card Settlement

Solution to the Dotin vibe-coding entry challenge: settle prepaid-card transactions
(top-ups, purchases, refunds) and report balances, fees, applied and rejected rows.

Python 3 standard library only, no install step.

## Run

```bash
bash run.sh /abs/path/feed.json /abs/path/outdir
```

Writes `result.json` (machine-readable result) and `index.html` (offline report page) into `outdir`.

## Test

```bash
bash test.sh            # samples + tests/cases, then a random cross-check
python3 selfcheck.py    # challenge pack checker
```

## Layout

- `src/settle.py`: settlement rules (integer-only fees, ordinal sort, dedupe, refunds, refund window)
- `src/page.py`: static HTML report
- `src/main.py`: entry point used by `run.sh`
- `tests/`: own test cases (`tests/cases/*`) and test runners
- `AGENTS.md`, `notes.md`: agent rules and working notes
