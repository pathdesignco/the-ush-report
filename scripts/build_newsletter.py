#!/usr/bin/env python3
"""Build the weekly USH Report newsletter (Python standard library only).

Reads feed.json (papers and trials) and the hand-picked news in index.html.
- If anything new landed in the last 7 days: a recap of it.
- Otherwise: a friendly highlight of one notable person or one charity,
  rotating by week so the same one is not repeated back to back.

Writes newsletter/YYYY-MM-DD.md and .html. If BUTTONDOWN_API_KEY is set it also
creates the email in Buttondown: as a DRAFT by default, or queued to send when
NEWSLETTER_SEND=true. Set NEWSLETTER_DATE=YYYY-MM-DD to test another date.
"""
import json, os, re, sys, html, urllib.request, urllib.error
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://pathdesignco.github.io/the-ush-report/"
MAX_PER_SECTION = 12

CHARITIES = [
    ("Usher Syndrome Society", "https://www.ushersyndromesociety.org/?p=4786",
     "A registered 501(c)(3) nonprofit that describes itself as the only research charity raising funds to find treatments for all types of Usher syndrome. Its page covers giving online, by check, by donor-advised fund and by stock."),
    ("Foundation Fighting Blindness", "https://give.fightingblindness.org/campaign/825528/donate",
     "Funds research into Usher syndrome and other inherited retinal diseases. Gifts made on its Usher syndrome page are unrestricted, so they support all of the Foundation's research, not Usher syndrome alone."),
    ("Ava's Voice", "https://avasvoice.org/supportush/",
     "A New Jersey nonprofit that runs the USHthis Summer Youth Camp and other programs for young people with Usher syndrome and their families. It is an official partner of the Usher Syndrome Coalition."),
    ("Usher Syndrome Coalition", "https://www.usher-syndrome.org/",
     "A nonprofit that says its mission is to raise awareness of Usher syndrome and speed up research. It also runs the USH Trust registry."),
]


def js_block(src, name):
    i = src.index("var %s=[" % name) + len("var %s=" % name)
    j = src.index("\n];", i) + 2
    return json.loads(src[i:j])


def md_link(text, url):
    return "[%s](%s)" % (text.replace("[", "(").replace("]", ")"), url)


def item_md(title, url, meta, summary):
    out = "- **%s**" % md_link(title, url)
    if meta:
        out += "  \n  %s" % meta
    if summary:
        out += "  \n  *AI summary:* %s" % summary
    return out


def main():
    et = ZoneInfo("America/New_York")
    today = date.fromisoformat(os.environ["NEWSLETTER_DATE"]) if os.environ.get("NEWSLETTER_DATE") else datetime.now(et).date()
    cutoff = (today - timedelta(days=7)).isoformat()
    feed = json.load(open(os.path.join(ROOT, "feed.json"), encoding="utf-8"))
    page = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    curated = js_block(page, "D")
    people = [p for g in js_block(page, "PEOPLE") for p in g[1]]

    papers = [p for p in feed["pubs"] if (p.get("added") or p.get("sortdate", "")) >= cutoff and p.get("sortdate", "") <= today.isoformat()]
    trials = [t for t in feed["trials"] if t.get("updated", "") >= cutoff]
    news = [r for r in curated if len(r[0]) == 10 and r[0] >= cutoff and r[0] <= today.isoformat()]
    papers.sort(key=lambda p: p.get("sortdate", ""), reverse=True)
    trials.sort(key=lambda t: t.get("updated", ""), reverse=True)
    news.sort(key=lambda r: r[0], reverse=True)
    total = len(papers) + len(trials) + len(news)

    L = []
    if total:
        subject = "The USH Report: %d new %s this week" % (total, "item" if total == 1 else "items")
        L += ["Hello, and happy Sunday. Here is what is new in Usher syndrome news, research and clinical trials since %s." % date.fromisoformat(cutoff).strftime("%B %-d"), ""]
        if news:
            L += ["## News and funding", ""]
            for r in news[:MAX_PER_SECTION]:
                L.append(item_md(r[3], r[6], "%s. Source: %s" % (date.fromisoformat(r[0]).strftime("%B %-d, %Y"), r[5]), r[7] if len(r) > 7 else ""))
            L.append("")
        if trials:
            L += ["## Clinical trials updated", ""]
            for t in trials[:MAX_PER_SECTION]:
                meta = " | ".join(x for x in [t.get("status"), t.get("phase"), t.get("sponsor"), "Updated " + t["updated"]] if x)
                L.append(item_md(t["title"], t["url"], meta, t.get("summary", "")))
            if len(trials) > MAX_PER_SECTION:
                L.append("- ...and %d more trials on the site." % (len(trials) - MAX_PER_SECTION))
            L.append("")
        if papers:
            L += ["## New research papers", ""]
            for p in papers[:MAX_PER_SECTION]:
                meta = " | ".join(x for x in [p.get("authors"), p.get("journal"), p.get("date")] if x)
                L.append(item_md(p["title"], p["url"], meta, p.get("summary", "")))
            if len(papers) > MAX_PER_SECTION:
                L.append("- ...and %d more papers on the site." % (len(papers) - MAX_PER_SECTION))
            L.append("")
        L += ["Summaries marked AI are written by a computer and can contain mistakes. Always check the source.", ""]
    else:
        week = today.isocalendar()[1] + today.year * 53
        pool = [("person", p) for p in people] + [("charity", c) for c in CHARITIES]
        # Alternate: odd weeks a person, even weeks a charity, cycling through each list.
        persons = [x for x in pool if x[0] == "person"]
        charities = [x for x in pool if x[0] == "charity"]
        kind, obj = persons[(week // 2) % len(persons)] if week % 2 else charities[(week // 2) % len(charities)]
        if kind == "person":
            name, role, desc, facts, links = obj[0], obj[1], obj[2], obj[3], obj[4]
            subject = "The USH Report: a quiet week, and a person to know"
            L += ["Hello, and happy Sunday. Nothing new landed in our Usher syndrome feed this week, so instead of a recap, here is someone worth knowing.", "",
                  "## %s" % name, "", "*%s*" % role, "", desc, ""]
            for f in facts[:2]:
                L.append("- " + f)
            L.append("")
            if links:
                L.append("Learn more: " + " | ".join(md_link(l[0], l[1]) for l in links) + ".")
                L.append("")
            L += ["You can meet more of the community on the %s." % md_link("Notable people page", SITE + "#people"), ""]
        else:
            name, url, blurb = obj
            subject = "The USH Report: a quiet week, and a way to help"
            L += ["Hello, and happy Sunday. Nothing new landed in our Usher syndrome feed this week, so here is one of the organizations working on it.", "",
                  "## %s" % name, "", blurb, "", "%s." % md_link("Visit %s" % name, url),
                  "", "Please check any charity's financial reports before you give. More options are on the %s." % md_link("Donate page", SITE + "#donate"), ""]
    L += ["---", "", "%s | %s | %s" % (md_link("Live feed", SITE + "#feed"), md_link("Resources", SITE + "#resources"), md_link("Accessibility statement", SITE + "#accessibility")), "",
          "This newsletter gives general information, not medical advice. If something here is hard to read or use, see the accessibility statement on the site to tell us how to report it."]
    body = "\n".join(L) + "\n"
    if body.startswith("---"):
        body = "\n" + body

    outdir = os.path.join(ROOT, "newsletter")
    os.makedirs(outdir, exist_ok=True)
    base = os.path.join(outdir, today.isoformat())
    open(base + ".md", "w", encoding="utf-8").write("Subject: %s\n\n%s" % (subject, body))
    open(base + ".html", "w", encoding="utf-8").write(to_html(subject, body))
    print("%s | new items: %d | %s" % (subject, total, base + ".md"))

    key = os.environ.get("BUTTONDOWN_API_KEY", "").strip()
    if not key:
        print("BUTTONDOWN_API_KEY not set: wrote files only, nothing sent.")
        return
    send = os.environ.get("NEWSLETTER_SEND", "").strip().lower() == "true"
    payload = {"subject": subject, "body": body, "status": "about_to_send" if send else "draft"}
    headers = {"Authorization": "Token " + key, "Content-Type": "application/json", "User-Agent": "the-ush-report-newsletter/1.0"}
    if send:
        headers["X-Buttondown-Live-Dangerously"] = "true"
    req = urllib.request.Request("https://api.buttondown.com/v1/emails", data=json.dumps(payload).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            print("Buttondown: HTTP %d (%s)" % (r.status, "queued to send" if send else "saved as draft"))
    except urllib.error.HTTPError as e:
        print("Buttondown error %d: %s" % (e.code, e.read().decode()[:400]), file=sys.stderr)
        sys.exit(1)


def inline(t):
    t = html.escape(t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)
    return t.replace("  \n", "<br>")


def to_html(subject, md):
    out, ul = [], False
    for block in md.split("\n"):
        pass
    lines = md.split("\n")
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("## "):
            if ul: out.append("</ul>"); ul = False
            out.append("<h2>%s</h2>" % inline(ln[3:]))
        elif ln.startswith("- "):
            if not ul: out.append("<ul>"); ul = True
            item = ln[2:]
            while i + 1 < len(lines) and lines[i + 1].startswith("  "):
                i += 1; item += "  \n" + lines[i].strip()
            out.append("<li>%s</li>" % inline(item))
        elif ln.strip() == "---":
            if ul: out.append("</ul>"); ul = False
            out.append("<hr>")
        elif ln.strip():
            if ul: out.append("</ul>"); ul = False
            out.append("<p>%s</p>" % inline(ln))
        i += 1
    if ul: out.append("</ul>")
    return ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            "<title>%s</title></head>\n<body style=\"margin:0;padding:1rem;background:#ffffff;color:#101312;font:1.125rem/1.6 Verdana,Arial,sans-serif\">"
            "<main style=\"max-width:40rem;margin:0 auto\"><h1 style=\"font-size:1.5rem\">%s</h1>\n%s\n</main></body></html>\n") % (html.escape(subject), html.escape(subject), "\n".join(out))


if __name__ == "__main__":
    main()
