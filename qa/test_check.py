"""Run with python -m unittest discover -s qa."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.sax.saxutils import escape

import check


class Validation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tone = subprocess.check_output([
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=duration=3",
            "-f", "mp3", "-"])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.audio = self.root / "episodes/2026-W52.mp3"
        self.audio.parent.mkdir()
        self.audio.write_bytes(self.tone)
        self.meta = self.root / "episodes.json"
        self.page = self.root / "index.html"
        self.feed = self.root / "feed.xml"
        self.text = "BENDY: " + ", ".join(check.DAYS) + ".\nBUB: All done!"
        self.e = dict(id="2026-W52", title="Week of December 26, 2026",
                      week_of="December 26, 2026", pub_date="Sat, 26 Dec 2026 14:00:00 +0000",
                      description=self.text, duration=3, bytes=len(self.tone),
                      meals=[dict(day=d, name="Peas & rice") for d in check.DAYS])
        self.meta.write_text(json.dumps([self.e]))
        url = check.BASE + "episodes/2026-W52.mp3"
        footer = Path(check.__file__).with_name("rss_footer.txt").read_text()
        self.feed.write_text(f"""<rss xmlns:i="http://www.itunes.com/dtds/podcast-1.0.dtd">
<channel><link>{check.BASE}</link><item><title>{self.e['title']}</title>
<guid isPermaLink="false">meal-plan-podcast:2026-W52</guid>
<pubDate>{self.e['pub_date']}</pubDate><link>{url}</link>
<enclosure url="{url}" type="audio/mpeg" length="{len(self.tone)}"/>
<i:duration>3</i:duration><description>{escape(self.text + footer)}</description>
</item></channel></rss>""")
        meals = "".join(f"<li>{d}: Peas &amp; rice</li>" for d in check.DAYS)
        self.page.write_text(f"""<section><h2>{self.e['title']}</h2>
<small>{self.e['pub_date']} &middot; 0 min</small>
<audio src="{url}"></audio><ul>{meals}</ul></section>""")

    def test_control_and_read_only(self):
        def contents():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = contents()
        self.assertTrue(check.audit(self.root)["ok"])
        self.assertEqual(before, contents())

    def test_truncated_endings_and_missing_day(self):
        for tail in ("BEND", "BUB: So tonight is", "BENDY: A quarter",
                     "BENDY: Tuesday", "BENDY: Brown the beef first,"):
            self.assertFalse(check.script_checks(self.text + "\n" + tail)["ending"])
        self.assertFalse(check.script_checks(self.text.replace("Tuesday", ""))["day_mentions"])
        self.assertFalse(check.script_checks("BUB:   \n" + self.text)["turns"])

    def test_corrupt_inputs(self):
        for file in (self.meta, self.feed, self.page):
            before = file.read_bytes()
            file.write_bytes(b"<")
            self.assertFalse(check.audit(self.root)["ok"])
            file.write_bytes(before)

    def failure(self, key):
        r = check.audit(self.root)
        self.assertFalse(r["ok"])
        self.assertIn(key, r["failed"] + r["episodes"][0]["failed"])

    @patch("check.measure", return_value=(3.1, 0))
    def test_metadata_mutations(self, _):
        for file, old, new, key in [
            (self.feed, "All done!", "New ending!", "rss"),
            (self.feed, "podcast:2026", "podcast:2025", "rss"),
            (self.feed, 'length="', 'length="9', "rss"),
            (self.feed, "26 Dec", "27 Dec", "rss"),
            (self.feed, "W52.mp3", "W51.mp3", "rss"),
            (self.page, "Peas", "Beans", "html"),
            (self.page, "W52.mp3", "W51.mp3", "html"),
            (self.meta, '"duration": 3', '"duration": 9', "duration"),
            (self.meta, "Sat,", "Sun,", "metadata"),
        ]:
            with self.subTest(old=old):
                before = file.read_text()
                file.write_text(before.replace(old, new))
                self.failure(key)
                file.write_text(before)
        self.meta.write_text(json.dumps([self.e, self.e]))
        self.failure("unique")
        self.assertIn("order", check.audit(self.root)["episodes"][1]["failed"])
        self.failure("counts")

    def test_inventory_and_audio(self):
        orphan = self.audio.with_name("orphan.mp3")
        orphan.write_bytes(self.tone)
        self.failure("inventory")
        orphan.unlink()
        self.audio.write_bytes(self.tone[:len(self.tone)//3])
        self.failure("size")
        self.audio.write_bytes(b"x" * len(self.tone))
        self.failure("decode")
        self.audio.unlink()
        self.failure("inventory")

    def test_missing_decoder(self):
        with patch("check.measure", side_effect=FileNotFoundError):
            self.failure("decode")

    def test_long_pause(self):
        with patch("check.measure", return_value=(3, 1)):
            self.failure("silence")
