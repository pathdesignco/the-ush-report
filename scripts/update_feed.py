#!/usr/bin/env python3
"""Refresh feed.json with the newest Usher syndrome papers (PubMed) and
trials (ClinicalTrials.gov). Standard library only. If a source fails, the
previous data for that source is kept instead of being wiped."""
import json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "feed.json")
UA = {"User-Agent": "the-ush-report-feed/1.0 (github.com/pathdesignco/the-ush-report)"}
N_PUBS, N_TRIALS = 30, 30


def get(url, tries=3):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            last = e
            time.sleep(2 * (k + 1))
    raise last


def pubs():
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    q = urllib.parse.urlencode({
        "db": "pubmed", "term": '"Usher syndrome"[Title/Abstract]',
        "retmax": N_PUBS, "sort": "pub_date", "retmode": "json", "tool": "the-ush-report"})
    ids = get(base + "esearch.fcgi?" + q)["esearchresult"]["idlist"]
    if not ids:
        raise RuntimeError("PubMed returned no ids")
    q = urllib.parse.urlencode({"db": "pubmed", "id": ",".join(ids),
                                "retmode": "json", "tool": "the-ush-report"})
    res = get(base + "esummary.fcgi?" + q)["result"]
    out = []
    for pid in ids:
        r = res.get(pid)
        if not r:
            continue
        au = [a.get("name", "") for a in r.get("authors", []) if a.get("name")]
        authors = ", ".join(au[:3]) + (" et al." if len(au) > 3 else "")
        out.append({
            "id": pid,
            "title": (r.get("title") or "").rstrip(".").strip(),
            "journal": r.get("fulljournalname") or r.get("source") or "",
            "date": r.get("pubdate") or "",
            "sortdate": r.get("sortpubdate", "")[:10].replace("/", "-"),
            "authors": authors,
            "url": "https://pubmed.ncbi.nlm.nih.gov/%s/" % pid,
        })
    return out


def trials():
    q = urllib.parse.urlencode({
        "query.cond": "Usher syndrome", "pageSize": N_TRIALS,
        "sort": "LastUpdatePostDate:desc", "format": "json",
        "fields": "NCTId,BriefTitle,OverallStatus,Phase,LeadSponsorName,LastUpdatePostDate,StartDate"})
    data = get("https://clinicaltrials.gov/api/v2/studies?" + q)
    out = []
    for s in data.get("studies", []):
        p = s.get("protocolSection", {})
        ident = p.get("identificationModule", {})
        st = p.get("statusModule", {})
        nct = ident.get("nctId")
        if not nct:
            continue
        out.append({
            "id": nct,
            "title": ident.get("briefTitle", ""),
            "status": (st.get("overallStatus") or "").replace("_", " ").title(),
            "phase": ", ".join(p.get("designModule", {}).get("phases", [])).replace("PHASE", "Phase ").replace("_", "").strip(),
            "sponsor": p.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {}).get("name", ""),
            "updated": st.get("lastUpdatePostDateStruct", {}).get("date", ""),
            "start": st.get("startDateStruct", {}).get("date", ""),
            "url": "https://clinicaltrials.gov/study/" + nct,
        })
    if not out:
        raise RuntimeError("ClinicalTrials.gov returned no studies")
    return out


def main():
    try:
        old = json.load(open(OUT, encoding="utf-8"))
    except Exception:
        old = {"pubs": [], "trials": []}
    new = {"pubs": old.get("pubs", []), "trials": old.get("trials", [])}
    ok = 0
    for key, fn in (("pubs", pubs), ("trials", trials)):
        try:
            new[key] = fn()
            ok += 1
        except Exception as e:
            print("WARNING: %s failed, keeping previous data: %s" % (key, e), file=sys.stderr)
    if ok == 0:
        print("Both sources failed; leaving feed.json unchanged.", file=sys.stderr)
        sys.exit(1)
    # Only touch the timestamp when the content changed, so unchanged runs make no commit.
    if (new["pubs"], new["trials"]) != (old.get("pubs"), old.get("trials")):
        new["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    else:
        new["updated"] = old.get("updated", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(new, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("pubs=%d trials=%d" % (len(new["pubs"]), len(new["trials"])))


if __name__ == "__main__":
    main()
