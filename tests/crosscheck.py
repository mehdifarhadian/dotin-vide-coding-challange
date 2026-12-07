"""Independent reference (datetime + exact fractions) vs run.sh on random feeds."""
import json, random, sys, subprocess, tempfile, os
from datetime import datetime
from fractions import Fraction
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def ref(feed):
    R = feed["feeRounding"]; bps = feed["feeBps"]; win = feed.get("refundWindowDays")
    inst = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    rows = sorted(feed["txs"], key=lambda t: (inst(t["at"]), t["txId"].encode()))
    bal = {a["accountId"]: a["openingBalance"] for a in feed["accounts"]}
    paid = {k: 0 for k in bal}
    orig = {}; applied = []; rejected = []; buys = {}; refunded = {}
    for t in rows:
        i = t["txId"]
        if i in orig:
            o = orig[i]
            rejected.append((i, "duplicate" if all(o.get(k) == t.get(k) for k in ("type","accountId","amount","originalTxId")) else "conflict")); continue
        orig[i] = t
        a = t["accountId"]
        if a not in bal: rejected.append((i, "unknown_account")); continue
        if t["amount"] <= 0: rejected.append((i, "invalid_amount")); continue
        fee = 0
        if t["type"] == "topup": bal[a] += t["amount"]
        elif t["type"] == "purchase":
            exact = Fraction(t["amount"] * bps, 10000) / R
            q = exact.numerator // exact.denominator
            rem = exact - q
            q = q + 1 if rem >= Fraction(1, 2) else q
            fee = int(q * R)
            if bal[a] < t["amount"] + fee: rejected.append((i, "insufficient_funds")); continue
            bal[a] -= t["amount"] + fee; paid[a] += fee; buys[i] = t; refunded[i] = 0
        else:
            b = buys.get(t.get("originalTxId"))
            if b is None or b["accountId"] != a: rejected.append((i, "unknown_original")); continue
            if win is not None and inst(t["at"]) - inst(b["at"]) > win * 86400: rejected.append((i, "out_of_window")); continue
            if t["amount"] > b["amount"] - refunded[b["txId"]]: rejected.append((i, "refund_exceeds")); continue
            refunded[b["txId"]] += t["amount"]; bal[a] += t["amount"]
        applied.append({"txId": i, "type": t["type"], "amount": t["amount"], "fee": fee})
    tot = {k: sum(x["amount"] for x in applied if x["type"] == k) for k in ("topup","purchase","refund")}
    return {"accounts": [{"accountId": k, "openingBalance": next(a["openingBalance"] for a in feed["accounts"] if a["accountId"] == k), "balance": bal[k], "feesPaid": paid[k]} for k in sorted(bal)],
            "fees": {"collected": sum(paid.values())}, "applied": applied,
            "rejected": [{"txId": i, "reason": r} for i, r in rejected], "totals": tot}

random.seed(7)
offs = ["+03:30", "-05:00", "Z", "+00:00", "+14:00", "-12:00"]
ids = ["E-9","E-10","a-1","B-1","T_1","t_1","Z","z","10","9","K-01","K-1"]
bad = 0
for n in range(150):
    accs = [{"accountId": a, "openingBalance": random.choice([0, 152300, 152299, 10**6, 10**9])} for a in random.sample(["A","a","B-1","a-1","C_3","9","10"], random.randint(0, 6))]
    names = [a["accountId"] for a in accs] + ["GHOST"]
    txs = []; seen = {}
    for _ in range(random.randint(0, 40)):
        tid = random.choice(ids) if random.random() < .5 else f"X{random.randint(0,30)}"
        t = {"txId": tid, "type": random.choice(["topup","purchase","purchase","refund"]), "accountId": random.choice(names),
             "amount": random.choice([0,-5,1,150000,1236000,385000,10051,500000,300000,200000,random.randint(1,10**6),10**8]),
             "at": f"2026-0{random.randint(3,5)}-{random.randint(1,28):02d}T{random.randint(0,23):02d}:{random.choice([0,30,45]):02d}:{random.choice([0,0,1]):02d}{random.choice(offs)}"}
        if t["type"] == "refund" and random.random() < .9:
            t["originalTxId"] = random.choice(ids + [x["txId"] for x in txs])
        # keep invariant: two versions of a txId never at the same instant
        from datetime import datetime as D
        k = D.fromisoformat(t["at"].replace("Z", "+00:00")).timestamp()
        if (tid, k) in seen: continue
        seen[(tid, k)] = 1; txs.append(t)
    feed = {"feeBps": random.choice([0,99,120,150,1000]), "feeRounding": random.choice([1,50,100,10000]), "accounts": accs, "txs": txs}
    if random.random() < .6: feed["refundWindowDays"] = random.choice([1,14,30,365])
    d = tempfile.mkdtemp(); fp = d + "/f.json"; json.dump(feed, open(fp, "w"))
    subprocess.run(["bash", "run.sh", fp, d], check=True, cwd=ROOT)
    got = json.load(open(d + "/result.json")); exp = ref(feed)
    if got != exp: bad += 1; print("MISMATCH", n, json.dumps(feed)[:200])
    if len(got["applied"]) + len(got["rejected"]) != len(txs): print("LEN FAIL", n)
print("crosscheck done, mismatches:", bad)
sys.exit(1 if bad else 0)
