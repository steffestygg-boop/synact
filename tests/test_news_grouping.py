import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from news_groups import group_news, group_with_sources


class NewsGroupingTests(unittest.TestCase):
    def test_swedish_articles_share_card_and_english_copy_is_excluded(self):
        items = [
            {"date": "2026-11-30", "title": "Cerenos vd avböjer omval till styrelsen, Joakim Söderström föreslås", "url": "https://mfn.se/a/cereno/styrelsen", "source": "MFN", "verified": True},
            {"date": "2026-11-30", "title": "Vd:n kliver av styrelsen i krisande Cereno", "url": "https://www.di.se/live/vd-n-kliver-av-styrelsen-i-krisande-cereno/", "source": "DI"},
            {"date": "2026-12-01", "title": "Joakim Söderström föreslås återvända som ordförande i Cereno", "url": "https://biostock.se/cerenos-nya-ordforande/", "source": "BioStock"},
            {"date": "2026-11-30", "title": "Nomination Committee presents proposal", "url": "https://mfn.se/a/cereno/board", "source": "MFN"},
            {"date": "2026-11-30", "title": "Cereno rekryterar till en studie", "url": "https://example.org/studie", "source": "News"},
        ]
        articles = group_news(items)
        self.assertEqual(len(articles), 2)
        board = next(a for a in articles if "Söderström" in a["title"])
        self.assertCountEqual([x["source"] for x in board["sources"]], ["MFN", "DI", "BioStock"])
        self.assertEqual(group_news(articles), articles)

    def test_press_release_match_titles_survive_refresh(self):
        items = [
            {"date": "2026-12-01", "title": "Bolaget publicerar sin rapport", "url": "https://example.org/sv/report", "match_titles": ["company publishes its interim report"]},
            {"date": "2026-12-01", "title": "Company publishes its interim report - MFN", "url": "https://example.org/en/report", "source": "MFN"},
        ]
        result = group_news(items)
        self.assertEqual(len(result), 1)
        self.assertEqual([x["url"] for x in result[0]["sources"]], [items[0]["url"]])


    def test_clipped_rss_translations_join_the_reviewed_weekly_event(self):
        day = "2026-12-03"
        release = "https://mfn.se/a/cereno/argentina-epimode"
        commentary = "https://biostock.se/cerenos-studie-i-argentina/"
        reviewed = {
            "date": day, "title": "Cereno får regulatoriskt klartecken för EPIMODE i Argentina",
            "url": release, "source": "Cereno Scientific", "editorial_verified": True,
            "summary": "Argentina har godkänt EPIMODE-studien.",
            "sources": [
                {"url": release, "source": "Cereno Scientific",
                 "title": "Cereno Scientific erhåller första regulatoriska godkännandet i Sydamerika – EPIMODE"},
                {"url": commentary, "source": "BioStock", "title": "Cereno får klartecken för EPIMODE i Argentina"},
            ],
            "match_titles": ["cereno scientific secures first regulatory approval in south america advancing epimode"],
        }
        rss = [
            {"date": day, "title": "Cereno Scientific erhåller första regulatoriska godkännandet i S... - MFN",
             "url": "https://news.google.com/rss/articles/swedish?oc=5", "source": "MFN"},
            {"date": day, "title": "Cereno Scientific Secures First Regulatory Approval in South Americ… - MFN",
             "url": "https://news.google.com/rss/articles/english?oc=5", "source": "MFN"},
        ]

        articles = group_news(rss + [reviewed])
        self.assertEqual(len(articles), 1)
        self.assertEqual(articles[0]["title"], reviewed["title"])
        self.assertEqual(articles[0]["summary"], reviewed["summary"])
        self.assertCountEqual([ref["url"] for ref in articles[0]["sources"]], [release, commentary])
        self.assertEqual(group_news(rss + articles), articles)

    def test_ambiguous_clipped_headline_keeps_distinct_events(self):
        prefix = "Bolaget meddelar att den internationella studien"
        items = [
            {"date": "2026-12-02", "title": title, "url": f"https://example.org/article/{index}"}
            for index, title in enumerate([
                prefix + " börjar i Sverige",
                prefix + " har uppnått sitt primära effektmått",
                prefix + "… - Exempel",
            ])
        ]
        self.assertEqual(len(group_news(items)), 3)

    def test_swedish_feed_headline_does_not_replace_a_reviewed_summary(self):
        href = "https://example.org/a/cereno/epimode-poster-2026"
        reviewed = {
            "date": "2026-12-11", "title": "Cereno presenterade EPIMODE vid CVCT",
            "url": href, "verified": True, "editorial_verified": True,
            "summary": "Det primära effektmåttet utvärderas efter 36 veckor.",
        }
        feed = {
            "date": "2026-12-11", "title": "Cereno presenterar studiens design vid konferensen",
            "url": href, "verified": False,
        }
        self.assertEqual(len(group_with_sources([reviewed, feed], [])), 1)
        result = group_with_sources([reviewed, feed], [])[0]
        self.assertTrue(result["verified"])
        self.assertEqual(result["summary"], reviewed["summary"])
