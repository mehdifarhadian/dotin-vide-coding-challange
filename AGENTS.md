# Card settlement: rules for coding agents

Run: `bash run.sh /abs/feed.json /abs/outdir` -> writes `result.json` and `index.html`. Python 3 stdlib only, code in `src/`.

## Hard rules
- Money is integers only (amount, balance, fee). Never use float/double or `round()`.
  Fee = `((2*amount*feeBps + 10000*R) // (20000*R)) * R` (exact halves round up).
- Sort by real instant of `at` (convert offsets, handle `Z`), then `txId` by plain ordinal
  comparison (Python `<` on str). Never locale compare, never file order or system TZ.
- First version of a txId is the original even if rejected; later copies are
  `duplicate` (same type/accountId/amount/originalTxId) or `conflict`, never applied.
- Check order: dup/conflict, unknown_account, invalid_amount, then topup/purchase/refund rules.
- Refund order: unknown_original, out_of_window (only if `refundWindowDays` is present: refund instant - purchase instant > days*86400 s), refund_exceeds.
- Rejected rows change nothing. Fees are never refunded.
- `result.json` has exactly the five keys accounts/fees/applied/rejected/totals; `accounts` sorted by accountId (ordinal).
- `index.html` is static (no JS, no network), with `data-k`/`data-v` (English digits) and `data-account` rows,
  each rejected txId next to its Persian reason label.

## Verify after every change
- `bash test.sh` (samples + tests/cases exact compare, then random cross-check against an independent reference).
- `python3 selfcheck.py` (checks samples, `tests/cases/*`, HTML contract).
- `expected.json` files in `tests/cases` are hand-computed: never regenerate them from the program output.
