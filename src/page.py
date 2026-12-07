"""Static, offline index.html for a settlement result (no JS, no network)."""
import base64
import os
from html import escape

_FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")


def _font_face():
    """Embed Vazirmatn (OFL) as data URIs so the page works offline."""
    out = []
    for weight in (400, 700):
        try:
            with open(os.path.join(_FONT_DIR, f"vazirmatn-{weight}.woff2"), "rb") as f:
                b64 = base64.b64encode(f.read()).decode("ascii")
        except OSError:
            continue  # fall back to system fonts
        out.append(
            "@font-face{font-family:Vazirmatn;font-weight:%d;font-display:swap;"
            "src:url(data:font/woff2;base64,%s) format('woff2')}" % (weight, b64)
        )
    return "".join(out)

REASONS = (
    "duplicate", "conflict", "unknown_account", "invalid_amount",
    "insufficient_funds", "unknown_original", "refund_exceeds", "out_of_window",
)
LABELS = {
    "duplicate": "تکراری",
    "conflict": "تعارض شناسه",
    "unknown_account": "حساب ناشناس",
    "invalid_amount": "مبلغ نامعتبر",
    "insufficient_funds": "موجودی ناکافی",
    "unknown_original": "خرید مرجع نامعتبر",
    "refund_exceeds": "بیشتر از مانده خرید",
    "out_of_window": "خارج از مهلت",
}
_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def fa(n):
    """Persian digits with thousands separator; sign kept in front."""
    s = f"{abs(n):,}".replace(",", "٬").translate(_FA)
    return ("-" if n < 0 else "") + s


def render(result, tx_count, daily=()):
    totals, fees = result["totals"], result["fees"]
    rej = result["rejected"]
    counts = {r: 0 for r in REASONS}
    for r in rej:
        counts[r["reason"]] += 1

    def stat(key, value, title, cls=""):
        return (f'<div class="card {cls}"><span class="t">{title}</span>'
                f'<div class="v" data-k="{key}" data-v="{value}">{fa(value)}</div></div>')

    cards = "".join([
        stat("fees.collected", fees["collected"], "کارمزد جمع‌شده (تومان)", "fee"),
        stat("totals.topup", totals["topup"], "جمع شارژ", "up"),
        stat("totals.purchase", totals["purchase"], "جمع خرید", "buy"),
        stat("totals.refund", totals["refund"], "جمع استرداد", "ref"),
        stat("rejected.count", len(rej), "تراکنش ردشده", "bad"),
    ])

    def net_cell(n):
        cls = "pos" if n > 0 else "neg" if n < 0 else "zero"
        return f'<td class="num {cls}">{fa(n)}</td>'

    rows = "".join(
        f'<tr data-account="{escape(a["accountId"])}">'
        f'<td class="id">{escape(a["accountId"])}</td>'
        f'<td class="num">{fa(a["openingBalance"])}</td>'
        f'{net_cell(a["balance"] - a["openingBalance"])}'
        f'<td class="num strong">{fa(a["balance"])}</td>'
        f'<td class="num">{fa(a["feesPaid"])}</td></tr>'
        for a in result["accounts"]
    )

    chips = "".join(
        f'<li class="chip{" on" if counts[r] else ""}">{LABELS[r]} '
        f'<span class="n" data-k="reason.{r}" data-v="{counts[r]}">{fa(counts[r])}</span></li>'
        for r in REASONS
    )

    chart = ""
    if daily:
        top = max(v for _, v in daily)
        bars = "".join(
            f'<li><span class="day" dir="ltr">{d}</span>'
            f'<span class="bar"><i style="width:{max(v * 100 // top, 1)}%"></i></span>'
            f'<span class="amt">{fa(v)}</span></li>'
            for d, v in daily
        )
        chart = (f'<section><h2>حجم خرید روزانه</h2><ul class="daily">{bars}</ul>'
                 '<p class="hint">روز به وقت تهران (۰۳:۳۰+) و فقط خریدهای اعمال‌شده</p></section>')

    if tx_count == 0:
        rej_html = '<p class="note" data-k="empty">تراکنشی وجود ندارد.</p>'
    elif not rej:
        rej_html = '<p class="note">هیچ تراکنشی رد نشد.</p>'
    else:
        rej_html = '<ul class="rejlist">' + "".join(
            f'<li><code dir="ltr">{escape(r["txId"])}</code> '
            f'<span class="badge {r["reason"]}">{LABELS[r["reason"]]}</span></li>'
            for r in rej
        ) + "</ul>"

    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>تسویه کارت</title>
<style>
{_font_face()}
:root{{--bg:#fff;--panel:#fff;--ink:#1b2a25;--mute:#5b6b65;--line:#dbe4e0;--brand:#0b6b43;
--up:#0b7a4b;--buy:#1d5fa8;--ref:#8a5a00;--bad:#b3261e;--fee:#5b3fa0}}
*{{box-sizing:border-box;caret-color:transparent;-webkit-tap-highlight-color:transparent}}
:root{{color-scheme:light}}
*:focus{{outline:none}}
body{{margin:0;font-family:Vazirmatn,Tahoma,"Segoe UI",sans-serif;background:var(--bg);color:var(--ink);line-height:1.7}}
main{{max-width:60rem;margin:0 auto;padding:1.5rem 1rem 3rem}}
h1{{margin:0 0 .25rem;color:var(--brand);font-size:1.7rem}}
.sub{{color:var(--mute);margin:0 0 1.5rem}}
h2{{font-size:1.1rem;margin:2rem 0 .75rem;padding-right:.6rem;border-right:4px solid var(--brand)}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(10rem,1fr));gap:.75rem}}
.card{{background:var(--panel);border:1px solid var(--line);border-top:4px solid var(--brand);border-radius:10px;padding:.8rem 1rem}}
.card .t{{display:block;font-size:.85rem;color:var(--mute)}}
.card .v{{font-size:1.5rem;font-weight:700;margin-top:.15rem}}
.card.up{{border-top-color:var(--up)}}.card.buy{{border-top-color:var(--buy)}}.card.ref{{border-top-color:var(--ref)}}
.card.bad{{border-top-color:var(--bad)}}.card.fee{{border-top-color:var(--fee)}}
.tablewrap{{overflow-x:auto;background:var(--panel);border:1px solid var(--line);border-radius:10px}}
table{{border-collapse:collapse;width:100%;min-width:34rem}}
th,td{{padding:.55rem .8rem;text-align:right;border-bottom:1px solid var(--line)}}
th{{background:var(--brand);color:#fff;font-weight:600;font-size:.9rem;white-space:nowrap}}
tbody tr:nth-child(even){{background:rgba(127,127,127,.07)}}tbody tr:last-child td{{border-bottom:0}}
td.id{{font-family:ui-monospace,Consolas,monospace;direction:ltr;text-align:right;font-weight:600}}
td.num{{font-variant-numeric:tabular-nums;direction:ltr;unicode-bidi:isolate}}.strong{{font-weight:700}}
.pos{{color:var(--up)}}.neg{{color:var(--bad)}}.zero{{color:var(--mute)}}
.chips{{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:.5rem}}
.chip{{background:var(--panel);border:1px solid var(--line);border-radius:999px;padding:.15rem .8rem;color:var(--mute);font-size:.9rem}}
.chip.on{{color:var(--ink);border-color:var(--bad)}}
.chip .n{{display:inline-block;min-width:1.5rem;text-align:center;margin-right:.3rem;border-radius:999px;background:var(--line);color:var(--ink);font-weight:700}}
.chip.on .n{{background:var(--bad);color:#fff}}
.rejlist{{list-style:none;margin:0;padding:0;background:var(--panel);border:1px solid var(--line);border-radius:10px}}
.rejlist li{{display:flex;align-items:center;gap:.8rem;padding:.5rem .9rem;border-bottom:1px solid var(--line)}}
.rejlist li:last-child{{border-bottom:0}}
.rejlist code{{font-family:ui-monospace,Consolas,monospace;font-weight:700;min-width:5rem}}
.badge{{border-radius:6px;padding:.05rem .6rem;font-size:.85rem;background:var(--line);color:var(--ink)}}
.badge.duplicate,.badge.conflict{{background:rgba(138,90,0,.18);color:var(--ref)}}
.badge.insufficient_funds,.badge.refund_exceeds,.badge.out_of_window{{background:rgba(179,38,30,.15);color:var(--bad)}}
.badge.unknown_account,.badge.unknown_original,.badge.invalid_amount{{background:rgba(29,95,168,.16);color:var(--buy)}}
.daily{{list-style:none;margin:0;padding:.4rem .9rem;background:var(--panel);border:1px solid var(--line);border-radius:10px}}
.daily li{{display:flex;align-items:center;gap:.8rem;padding:.3rem 0}}
.daily .day{{font-family:ui-monospace,Consolas,monospace;min-width:6.5rem;color:var(--mute);text-align:right}}
.daily .bar{{flex:1;background:var(--line);border-radius:6px;height:.9rem;overflow:hidden}}
.daily .bar i{{display:block;height:100%;background:var(--buy);border-radius:6px}}
.daily .amt{{min-width:6rem;text-align:left;font-variant-numeric:tabular-nums}}
.hint{{color:var(--mute);font-size:.85rem;margin:.4rem 0 0}}
.note{{background:var(--panel);border:1px dashed var(--line);border-radius:10px;padding:1rem;text-align:center;color:var(--mute)}}
</style>
</head>
<body>
<main>
<h1>تسویه کارت</h1>
<p class="sub">خلاصه وضعیت حساب‌ها، کارمزد و تراکنش‌های ردشده (مبالغ به تومان)</p>
<section><h2>خلاصه</h2><div class="cards">{cards}</div></section>
<section><h2>حساب‌ها</h2>
<div class="tablewrap"><table><thead><tr><th>حساب</th><th>موجودی اول</th><th>تغییر خالص</th><th>موجودی نهایی</th><th>کارمزد پرداخت‌شده</th></tr></thead>
<tbody>{rows}</tbody></table></div></section>
{chart}
<section><h2>دلایل رد</h2><ul class="chips">{chips}</ul></section>
<section><h2>فهرست ردشده‌ها</h2>{rej_html}</section>
</main>
</body>
</html>
"""
