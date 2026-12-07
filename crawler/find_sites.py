"""Weekly finder for new guest-post sites. Standard library only.

Reads Google Alerts RSS feeds (private/crawler/feeds.txt) and seed domains (private/crawler/seeds.txt),
checks each new domain for an offer page, topic fit and spam signals,
and adds the results to private/data/finds.json. tools/vault.py locks them into vault.json.
"""
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
from datetime import date
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "private"
FINDS = ROOT / "data" / "finds.json"
PIPELINE = ROOT / "data" / "pipeline.json"
UA = "GetCTN-site-finder/1.0 (weekly research crawler)"
DELAY = 3
MAX_NEW = 25

OFFER_PATHS = ["write-for-us", "contribute", "guest-post", "submit-article", "contributors",
               "advertise", "advertising", "sponsored-content", "media-kit", "press-releases"]
OFFER_WORDS = re.compile(r"write for us|guest (post|article|author)|contribut|submit (an |your )?article|"
                         r"sponsored (content|article|post)|advertis|media kit|press release", re.I)
TOPIC_WORDS = ["africa", "african", "freight", "shipping", "logistics", "cargo", "customs", "export",
               "import", "port", "forwarder", "supply chain", "trade compliance", "maritime",
               "ectn", "besc", "cargo tracking"]
SPAM_WORDS = {
    "casino or betting": r"\bcasinos?\b|\bbetting\b|slot machines?|\bpoker\b",
    "crypto": r"\bcrypto(currency|currencies)?\b|\bbitcoin\b",
    "adult or CBD": r"\bcbd\b|adult (content|sites?)|\bescorts?\b",
    "any topic": r"all niches|any niche|general niche|(accept|publish|cover)\w* (guest )?(posts? |articles? )?(on |in |about )?(any|all) (topics?|niches?)",
    "sells links": r"dofollow (link|backlink)s? (for sale|available)|buy (a )?backlinks?|link insertion",
}
SKIP_DOMAINS = {"google.com", "youtube.com", "linkedin.com", "facebook.com", "twitter.com", "x.com",
                "wikipedia.org", "medium.com", "reddit.com", "getctn.com", "scktr.com", "itrdubai.com"}


def domain_of(url):
    host = urllib.parse.urlparse(url).netloc.lower().split(":")[0]
    return host[4:] if host.startswith("www.") else host


def unwrap_google(url):
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    return q["url"][0] if "google." in url and "url" in q else url


def fetch(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read(400_000).decode("utf-8", "ignore")


def page_text(markup):
    markup = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", markup)
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", markup))).strip()


def page_title(markup):
    m = re.search(r"(?is)<title[^>]*>(.*?)</title>", markup)
    return unescape(m.group(1)).strip()[:120] if m else ""


def feed_links(xml_text):
    root = ET.fromstring(xml_text)
    links = []
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag == "link":
            href = el.get("href") or (el.text or "").strip()
            if href:
                links.append(unwrap_google(href))
    return links


def topic_score(text):
    low = text.lower()
    hits = sum(1 for w in TOPIC_WORDS if re.search(r"\b" + w + r"s?\b", low))
    africa = re.search(r"\bafrica", low) is not None
    return min(5, hits // 2 + (1 if africa else 0)), hits


def spam_flags(text):
    return [name for name, rx in SPAM_WORDS.items() if re.search(rx, text, re.I)]


def manual_row(dom, why):
    return {"domain": dom, "title": why, "topic_fit": None, "topic_hits": 0,
            "offer_page": "", "spam_flags": [], "verdict": "Manual"}


def verdict(topic, offer_url, flags):
    if flags:
        return "Skip"
    if topic >= 3 and offer_url:
        return "Check"
    if topic >= 3:
        return "Ask"
    return "Skip"


def allowed(robots_cache, url):
    base = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(url))
    if base not in robots_cache:
        rp = urllib.robotparser.RobotFileParser(base + "/robots.txt")
        try:
            rp.read()
        except Exception:
            rp = None
        robots_cache[base] = rp
    rp = robots_cache[base]
    return rp is None or rp.can_fetch(UA, url)


def check_domain(dom, robots_cache):
    home = f"https://{dom}/"
    if not allowed(robots_cache, home):
        return manual_row(dom, "Blocks automatic checks (robots.txt): check by hand")
    _, markup = fetch(home)
    text = page_text(markup)
    topic, hits = topic_score(text)
    flags = spam_flags(text)
    offer_url = ""
    if topic >= 2 and not flags:
        for path in OFFER_PATHS:
            url = home + path + "/"
            if not allowed(robots_cache, url):
                continue
            time.sleep(DELAY)
            try:
                status, body = fetch(url)
            except Exception:
                continue
            if status == 200 and OFFER_WORDS.search(page_text(body)[:5000]):
                offer_url = url
                flags = spam_flags(page_text(body))
                break
    return {"domain": dom, "title": page_title(markup), "topic_fit": topic, "topic_hits": hits,
            "offer_page": offer_url, "spam_flags": flags, "verdict": verdict(topic, offer_url, flags)}


def lines(path):
    if not path.exists():
        return []
    return [l.strip() for l in path.read_text().splitlines() if l.strip() and not l.startswith("#")]


def known_domains(finds):
    known = {f["domain"] for f in finds}
    pipe = json.loads(PIPELINE.read_text())
    known |= {domain_of(s["url"]) for s in pipe["sites"]}
    return known | SKIP_DOMAINS


def main():
    finds = json.loads(FINDS.read_text()) if FINDS.exists() else []
    known = known_domains(finds)
    queue = []
    for feed in lines(ROOT / "crawler" / "feeds.txt"):
        try:
            _, xml_text = fetch(feed)
            for link in feed_links(xml_text):
                queue.append((domain_of(link), "Google Alert", link))
        except Exception as e:
            print("feed failed:", feed[:60], e, file=sys.stderr)
        time.sleep(DELAY)
    queue += [(domain_of("https://" + d if "://" not in d else d), "seed list", "") for d in lines(ROOT / "crawler" / "seeds.txt")]

    robots_cache, added, seen = {}, 0, set()
    for dom, source, link in queue:
        if not dom or dom in known or dom in seen or any(dom.endswith("." + s) for s in SKIP_DOMAINS):
            continue
        seen.add(dom)
        if added >= MAX_NEW:
            break
        try:
            row = check_domain(dom, robots_cache)
        except urllib.error.HTTPError as e:
            if e.code not in (401, 403, 429):
                print("skip", dom, e, file=sys.stderr)
                continue
            row = manual_row(dom, f"Blocks automatic checks (HTTP {e.code}): check by hand")
        except Exception as e:
            print("skip", dom, e, file=sys.stderr)
            continue
        finally:
            time.sleep(DELAY)
        row.update({"found_on": date.today().isoformat(), "source": source, "source_link": link})
        finds.append(row)
        added += 1
        print(f"{row['verdict']:5} {dom} topic={row['topic_fit']} offer={bool(row['offer_page'])} flags={row['spam_flags']}")

    order = {"Check": 0, "Ask": 1, "Manual": 2, "Skip": 3}
    finds.sort(key=lambda f: (order[f["verdict"]], -(f["topic_fit"] or 0), f["domain"]))
    FINDS.write_text(json.dumps(finds, indent=2, ensure_ascii=False) + "\n")
    status = {"last_run": date.today().isoformat(), "new": added, "total": len(finds),
              "feeds": len(lines(ROOT / "crawler" / "feeds.txt")), "seeds": len(lines(ROOT / "crawler" / "seeds.txt"))}
    (ROOT / "data" / "crawler_status.json").write_text(json.dumps(status, indent=2) + "\n")
    print(f"{added} new domains, {len(finds)} in total")


if __name__ == "__main__":
    main()
