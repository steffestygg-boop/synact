import importlib.util
from pathlib import Path
import re
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("update_market_data", ROOT / "scripts/update_market_data.py")
MARKET = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MARKET)


class MarketShortTests(unittest.TestCase):
    def test_only_equally_recent_or_newer_short_positions_replace_existing_value(self):
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        field = r"(<!-- market:short -->)(.*?)(<!-- /market:short -->)"
        for label in ("position", "tidigare avläsning"):
            prior = f"<strong>0,79 %</strong><a>FI · {label} 2026-12-02</a>"
            sample = re.sub(field, lambda match: match[1] + prior + match[3], page, flags=re.S)
            for position in ("2023-09-13", "2026-12-02", "2026-12-05"):
                with self.subTest(label=label, position=position):
                    register = f"{MARKET.COMPANY} AB 549300RRYIEFEQ72N546 {position} 1,50 |"
                    with patch.object(MARKET, "fetch", side_effect=lambda url: register if url == MARKET.FI else ""):
                        updated = MARKET.refresh(sample)
                    short = re.search(field, updated, re.S)[2]
                    if position < "2026-12-02":
                        self.assertTrue(short.startswith(prior))
                        self.assertIn("Ny uppgift saknas", short)
                    else:
                        self.assertIn("<strong>1,50 %</strong>", short)
                        self.assertNotIn("Ny uppgift saknas", short)
