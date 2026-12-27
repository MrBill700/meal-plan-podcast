"""Read-only checks for a complete staged podcast directory. JSON to stdout."""
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from email.utils import format_datetime, parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = "https://mrbill700.github.io/meal-plan-podcast/"
DAYS = "Sunday Monday Tuesday Wednesday Thursday Friday".split()
DURATION = "{http://www.itunes.com/dtds/podcast-1.0.dtd}duration"


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Page(HTMLParser):
    """Collect the static publisher's section fields in display order."""
    def __init__(self):
        super().__init__()
        self.rows = []
        self.row = self.field = None

    def handle_starttag(self, tag, attrs):
        if tag == "section":
            if self.row is not None:
                raise ValueError
            self.row = {key: [] for key in ("audio", "h2", "li", "small")}
        elif tag == "audio":
            if self.row is None:
                raise ValueError
            self.row["audio"].append(dict(attrs).get("src"))
        elif self.row is not None and tag in ("h2", "li", "small"):
            if self.field:
                raise ValueError
            self.field = tag
            self.row[tag].append("")

    def handle_data(self, data):
        if self.field:
            self.row[self.field][-1] += data

    def handle_endtag(self, tag):
        if tag == "section":
            if self.row is None or self.field:
                raise ValueError
            self.rows.append(self.row)
            self.row = None
        elif tag == self.field:
            self.field = None


def script_checks(script):
    turns = [s.strip() for s in script.splitlines() if s.strip()]
    return {
        "turns": bool(turns) and all(re.fullmatch(r"(BUB|BENDY):\s+.*\w.*", t) for t in turns),
        "ending": bool(re.search(r"""[.!?]["'”’]?\s*$""", script)),
        "day_mentions": all(re.search(rf"\b{day}\b", script, re.I) for day in DAYS),
    }


def measure(path):
    proc = subprocess.run([
        "ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-xerror",
        "-f", "mp3", "-i", str(path), "-map", "0:a:0",
        "-af", "silencedetect=noise=-45dB:d=2", "-progress", "pipe:1",
        "-f", "null", "-"
    ], capture_output=True, timeout=120, check=True)
    times = re.findall(rb"^out_time_us=(\d+)$", proc.stdout, re.M)
    if not times or int(times[-1]) <= 0:
        raise ValueError
    return int(times[-1]) / 1e6, len(re.findall(rb"silence_start:", proc.stderr))


def inspect_audio(path, episode, record):
    checks = record["checks"]
    checks.update(dict.fromkeys(("size", "decode", "duration", "silence"), "unavailable"))
    if not path.is_file() or path.is_symlink():
        checks["size"] = False
        return
    raw = path.read_bytes()
    record["audio_sha256"] = digest(raw)
    checks["size"] = len(raw) == episode["bytes"]
    try:
        seconds, pauses = measure(path)
    except (OSError, subprocess.SubprocessError, ValueError):
        checks["decode"] = False
        return
    record.update(seconds=seconds, long_pauses=pauses)
    checks.update(decode=True, duration=abs(seconds - episode["duration"]) < 1,
                  silence=pauses == 0)


def rss_matches(item, e, url, footer):
    expected = {"guid": "meal-plan-podcast:" + e["id"], "title": e["title"],
                "link": url, "pubDate": e["pub_date"], DURATION: str(e["duration"]),
                "description": e["description"] + footer}
    for tag, value in expected.items():
        nodes = item.findall(tag)
        if len(nodes) != 1 or nodes[0].text != value or len(nodes[0]):
            return False
    return (item.find("guid").get("isPermaLink") == "false"
            and len(item.findall("enclosure")) == 1
            and item.find("enclosure").attrib == {
                "length": str(e["bytes"]), "url": url, "type": "audio/mpeg"})


def inspect(root, report):
    checks = report["checks"]
    files = {}
    for name in ("episodes.json", "feed.xml", "index.html"):
        files[name] = (root / name).read_bytes()
    report["file_sha256"] = {k: digest(v) for k, v in files.items()}
    episodes = json.loads(files["episodes.json"])
    if not isinstance(episodes, list) or not episodes:
        raise ValueError
    feed = ET.fromstring(files["feed.xml"])
    checks["channel"] = (feed.tag == "rss" and len(feed.findall("channel")) == 1
                         and feed.findtext("channel/link") == BASE)
    items = feed.findall("channel/item")
    page = Page()
    page.feed(files["index.html"].decode())
    page.close()
    checks["counts"] = len(episodes) == len(items) == len(page.rows) and page.row is None
    ids = [e["id"] for e in episodes]
    if not all(re.fullmatch(r"\d{4}-W\d\d", i, re.ASCII) for i in ids):
        raise ValueError
    checks["unique"] = len(ids) == len(set(ids))
    folder = root / "episodes"
    actual = {p.relative_to(folder).as_posix() for p in folder.rglob("*")
              if p.suffix.lower() == ".mp3"}
    expected = {i + ".mp3" for i in ids}
    checks["inventory"] = actual == expected
    report["orphan_count"] = len(actual - expected)
    footer = Path(__file__).with_name("rss_footer.txt").read_text(encoding="utf-8")
    previous = None
    for n, e in enumerate(episodes):
        key = e["id"]
        date = parsedate_to_datetime(e["pub_date"])
        if date.tzinfo is None:
            raise ValueError
        week = date.strftime("%B %d, %Y")
        url = BASE + "episodes/" + key + ".mp3"
        script = e["description"]
        flags = script_checks(script)
        flags["metadata"] = (date.strftime("%G-W%V") == key
                             and format_datetime(date.astimezone(timezone.utc)) == e["pub_date"]
                             and e["week_of"] == week and e["title"] == "Week of " + week
                             and all(type(e[k]) is int and e[k] > 0 for k in ("bytes", "duration")))
        flags["order"] = previous is None or date < previous
        previous = date
        meals = e["meals"]
        flags["schedule"] = ([m["day"] for m in meals] == DAYS
                             and all(m["name"].strip() for m in meals))
        flags["rss"] = n < len(items) and rss_matches(items[n], e, url, footer)
        flags["html"] = n < len(page.rows) and page.rows[n] == {
            "audio": [url], "h2": [e["title"]],
            "small": [f"{e['pub_date']} · {e['duration'] // 60} min"],
            "li": [m["day"] + ": " + m["name"] for m in meals]}
        record = {"id": key, "script_sha256": digest(script.encode()), "checks": flags}
        report["episodes"].append(record)
        inspect_audio(folder / (key + ".mp3"), e, record)


def audit(root):
    report = {"started_utc": datetime.now(timezone.utc).isoformat(),
              "schema": 1, "validator": "1.0", "scope": "artifact_review",
              "publication": "not_evaluated", "checks": {}, "episodes": []}
    try:
        inspect(Path(root), report)
    except (OSError, ValueError, TypeError, IndexError, KeyError, AttributeError,
            OverflowError, ET.ParseError, RecursionError) as exc:
        report["error"] = type(exc).__name__
    for row in [*report["episodes"], report]:
        row["failed"] = [k for k, v in row["checks"].items() if v is not True]
    report["ok"] = not (report.get("error") or report["failed"]
                        or any(row["failed"] for row in report["episodes"]))
    return report


if __name__ == "__main__":
    if len(sys.argv) > 2:
        sys.exit("usage: python qa/check.py [directory]")
    result = audit(sys.argv[1] if len(sys.argv) == 2 else ".")
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["ok"] else 1)
