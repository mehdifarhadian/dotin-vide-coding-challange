"""Card settlement rules (phase 1). Money is always a Python int, never float."""
import re

_AT = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:([+-])(\d{2}):(\d{2})|(Z))$"
)


def _days_from_civil(y, m, d):
    # Howard Hinnant's algorithm: days since 1970-01-01, no datetime needed.
    y -= m <= 2
    era = (y if y >= 0 else y - 399) // 400
    yoe = y - era * 400
    doy = (153 * (m + (-3 if m > 2 else 9)) + 2) // 5 + d - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    return era * 146097 + doe - 719468


def to_instant(at):
    """Real instant (UTC epoch seconds) of an ISO timestamp with offset."""
    y, mo, d, h, mi, s, sign, oh, om, z = _AT.match(at).groups()
    secs = _days_from_civil(int(y), int(mo), int(d)) * 86400
    secs += int(h) * 3600 + int(mi) * 60 + int(s)
    if z:
        return secs
    offset = int(oh) * 3600 + int(om) * 60
    return secs - offset if sign == "+" else secs + offset


def fee_for(amount, fee_bps, rounding):
    # Nearest multiple of `rounding` of amount*bps/10000, exact halves go up.
    return ((2 * amount * fee_bps + 10000 * rounding) // (20000 * rounding)) * rounding


def settle(feed):
    fee_bps = feed["feeBps"]
    rounding = feed["feeRounding"]
    balances = {a["accountId"]: a["openingBalance"] for a in feed["accounts"]}
    fees_paid = {a["accountId"]: 0 for a in feed["accounts"]}

    # Plain code-point comparison of txId (ordinal), not locale-aware.
    order = sorted(feed["txs"], key=lambda t: (to_instant(t["at"]), t["txId"]))

    first_seen = {}      # txId -> original row (even if it was rejected)
    purchases = {}       # txId -> [accountId, amount, refunded_so_far, instant]
    window = feed.get("refundWindowDays")  # phase 2: optional, 1..365
    applied, rejected = [], []
    totals = {"topup": 0, "purchase": 0, "refund": 0}

    def reject(tx, reason):
        rejected.append({"txId": tx["txId"], "reason": reason})

    for tx in order:
        tid = tx["txId"]
        if tid in first_seen:
            o = first_seen[tid]
            same = all(
                o.get(k) == tx.get(k)
                for k in ("type", "accountId", "amount", "originalTxId")
            )
            reject(tx, "duplicate" if same else "conflict")
            continue
        first_seen[tid] = tx

        acc, amount, typ = tx["accountId"], tx["amount"], tx["type"]
        if acc not in balances:
            reject(tx, "unknown_account")
            continue
        if amount <= 0:
            reject(tx, "invalid_amount")
            continue

        fee = 0
        if typ == "topup":
            balances[acc] += amount
        elif typ == "purchase":
            fee = fee_for(amount, fee_bps, rounding)
            if balances[acc] < amount + fee:
                reject(tx, "insufficient_funds")
                continue
            balances[acc] -= amount + fee
            fees_paid[acc] += fee
            purchases[tid] = [acc, amount, 0, to_instant(tx["at"])]
        else:  # refund
            p = purchases.get(tx.get("originalTxId"))
            if p is None or p[0] != acc:
                reject(tx, "unknown_original")
                continue
            if window is not None and to_instant(tx["at"]) - p[3] > window * 86400:
                reject(tx, "out_of_window")
                continue
            if amount > p[1] - p[2]:
                reject(tx, "refund_exceeds")
                continue
            p[2] += amount
            balances[acc] += amount

        totals[typ] += amount
        applied.append({"txId": tid, "type": typ, "amount": amount, "fee": fee})

    accounts = [
        {
            "accountId": aid,
            "openingBalance": opening,
            "balance": balances[aid],
            "feesPaid": fees_paid[aid],
        }
        for aid, opening in sorted(
            ((a["accountId"], a["openingBalance"]) for a in feed["accounts"]),
            key=lambda x: x[0],
        )
    ]
    return {
        "accounts": accounts,
        "fees": {"collected": sum(fees_paid.values())},
        "applied": applied,
        "rejected": rejected,
        "totals": totals,
    }


def _civil_from_days(z):
    z += 719468
    era = (z if z >= 0 else z - 146096) // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y = yoe + era * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    m = mp + (3 if mp < 10 else -9)
    return y + (m <= 2), m, d


def daily_purchase_volume(feed, result):
    """Applied purchase amount per Tehran-local day (UTC+03:30). Page-only data."""
    applied = {a["txId"] for a in result["applied"] if a["type"] == "purchase"}
    seen, days = set(), {}
    for tx in sorted(feed["txs"], key=lambda t: (to_instant(t["at"]), t["txId"])):
        if tx["txId"] in seen:
            continue
        seen.add(tx["txId"])
        if tx["txId"] in applied:
            day = (to_instant(tx["at"]) + 12600) // 86400
            days[day] = days.get(day, 0) + tx["amount"]
    return [("%04d-%02d-%02d" % _civil_from_days(d), v) for d, v in sorted(days.items())]
