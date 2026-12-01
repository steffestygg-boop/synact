import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from news_groups import group_news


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
