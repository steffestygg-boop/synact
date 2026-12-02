"""Refresh the chronological news feed from issuer releases and Swedish news search."""
import datetime as dt
import json

from news_groups import group_with_sources
from update_weekly_news import CONFIG, DATA, ISSUER, LOCAL_TZ, issuer_press_events, pending_news_reviews, rss_events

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
    archive = json.loads((DATA / "weekly_news.json").read_text(encoding="utf-8"))
    archived_events = [e for week in archive["weeks"] for e in week.get("events", [])]
    ordered = group_with_sources(previous["items"] + releases + headlines, archived_events)
    visible = []
    auto_count = 0
    for item in ordered:
        if not item.get("verified"):
            if auto_count >= 24:
                continue
            auto_count += 1
        visible.append(item)
    payload = dict(updated_at=dt.datetime.now(LOCAL_TZ).isoformat(timespec="seconds"),
                   feed="Bolagens pressmeddelanden, källgranskade notiser och nyhetsrubriker",
                   items=visible, source_errors=issuer_errors + rss_errors)
    payload["pending_reviews"] = pending_news_reviews(releases, previous.get("pending_reviews", []))
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
