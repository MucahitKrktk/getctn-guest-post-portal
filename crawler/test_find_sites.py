import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_sites as fs


class FinderTests(unittest.TestCase):
    def test_unwrap_google_alert_link(self):
        url = "https://www.google.com/url?rct=j&sa=t&url=https://www.example.co.za/news/a&ct=ga"
        self.assertEqual(fs.unwrap_google(url), "https://www.example.co.za/news/a")

    def test_domain_drops_www(self):
        self.assertEqual(fs.domain_of("https://www.freightnews.co.za/advertise"), "freightnews.co.za")

    def test_feed_links_atom(self):
        xml = ('<feed xmlns="http://www.w3.org/2005/Atom"><entry>'
               '<link href="https://www.google.com/url?url=https://a.com/x&amp;ct=ga"/></entry></feed>')
        self.assertEqual(fs.feed_links(xml), ["https://a.com/x"])

    def test_topic_score_uses_whole_words(self):
        self.assertEqual(fs.topic_score("This is important information")[1], 0)
        score, hits = fs.topic_score("African freight forwarders, customs and shipping to the port")
        self.assertGreaterEqual(score, 3)

    def test_spam_flags(self):
        self.assertEqual(fs.spam_flags("Book a delivery time slot at the port"), [])
        self.assertIn("casino or betting", fs.spam_flags("best bitcoin casino slots"))
        self.assertIn("any topic", fs.spam_flags("We accept guest posts on all niches"))
        self.assertIn("any topic", fs.spam_flags("We publish articles on any topic"))
        self.assertEqual(fs.spam_flags("Search: All topics, All sections"), [])

    def test_verdict(self):
        self.assertEqual(fs.verdict(4, "https://x/write-for-us/", []), "Check")
        self.assertEqual(fs.verdict(4, "", []), "Ask")
        self.assertEqual(fs.verdict(5, "https://x/", ["crypto"]), "Skip")
        self.assertEqual(fs.verdict(1, "https://x/", []), "Skip")


if __name__ == "__main__":
    unittest.main()
