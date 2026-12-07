import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from settle import settle, daily_purchase_volume  # noqa: E402
from page import render  # noqa: E402


def main(feed_path, outdir):
    with open(feed_path, "rb") as f:
        feed = json.loads(f.read().decode("utf-8-sig"))
    result = settle(feed)
    with open(os.path.join(outdir, "result.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render(result, len(feed["txs"]), daily_purchase_volume(feed, result)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
