"""Refresh the chronological news feed from issuer releases and Swedish news search."""
import datetime as dt
import json

from update_weekly_news import CONFIG, DATA, ISSUER, LOCAL_TZ, issuer_press_events, rss_events

SLUG = {"cereno": "cereno-scientific", "isofol": "isofol-medical", "synact": "synact-pharma"}[ISSUER]


def main():
    path = DATA / "news.json"
    previous = json.loads(path.read_text(encoding="utf-8"))
    today = dt.datetime.now(LOCAL_TZ).date()
    start = today - dt.timedelta(days=90)
    releases, issuer_errors = issuer_press_events(start, today, SLUG)
    headlines, rss_errors = rss_events([f'"{ISSUER}" when:90d'], start, today)
    aliases = CONFIG[ISSUER]["aliases"]
    headlines = [item for item in headlines if any(a in item["title"].casefold() for a in aliases)]
    if not releases and not headlines:
        raise RuntimeError("Ingen källa gav aktuella rubriker. Föregående nyhetsfil bevaras.")
    items = {item["url"]: item for item in previous["items"]}
    for item in releases + headlines:
        if item["url"] not in items:
            items[item["url"]] = {key: item[key] for key in ("title", "url", "source", "date")}
        if item.get("published_at"):
            items[item["url"]]["published_at"] = item["published_at"]
    ordered = sorted(items.values(), key=lambda i: (i["date"], i.get("published_at", ""), bool(i.get("verified"))), reverse=True)
    visible = []
    seen_titles = set()
    auto_count = 0
    for item in ordered:
        headline = (item["date"], item["title"].casefold(), item["source"].casefold())
        if headline in seen_titles:
            continue
        seen_titles.add(headline)
        if not item.get("verified"):
            if auto_count >= 24:
                continue
            auto_count += 1
        visible.append(item)
    payload = dict(updated_at=dt.datetime.now(LOCAL_TZ).isoformat(timespec="seconds"),
                   feed="Bolagens pressmeddelanden, källgranskade notiser och nyhetsrubriker",
                   items=visible, source_errors=issuer_errors + rss_errors)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
