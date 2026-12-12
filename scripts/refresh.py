"""Hourly refresh for Job Seeker.

Pulls US-remote postings from Himalayas, Remotive and (with a key) USAJobs.gov,
keeps program/project, strategy/ops/chief-of-staff and GRC/risk/audit roles,
merges them into data/jobs.json, newest first.

Environment:
  USAJOBS_EMAIL, USAJOBS_KEY  optional; USAJobs is skipped without both.
"""
import json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
NOW = datetime.now(timezone.utc)
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "jobs.json")
UA = "job-seeker-feed/1.0 (personal use)"
KEEP_DAYS = 45

FAMILY = [
    ("grc", r"\b(grc|governance|risk|compliance|audit|controls?|privacy|regulatory|sox|assurance)\b"),
    ("ops", r"\b(chief of staff|strategy|strategic|operations|business operations|transformation|operating rhythm|enablement)\b"),
    ("pm", r"\b(program|project|pmo|portfolio|delivery|tpm|engagement manager|management analyst)\b"),
]
DROP = r"\b(sales|account executive|account manager|marketing|engineer|developer|attorney|lawyer|counsel|nurse|clinical|physician|recruiter|designer|scientist|intern|teacher|driver|technician|mentor)\b"
SENIOR_OK = r"\b(manager|director|lead|head|principal|chief|vp|vice president|senior|sr|analyst|advisor|specialist|officer|auditor)\b"


LEAVE_RX = re.compile(r"\b(maternity|paternity|parental|family|caregiver|birthing|bonding|baby|new parent)[\s-]*(?:and\s+\w+\s+)?(?:/\s*\w+\s+)?leave\b", re.I)


def leave(html):
    """Label for a posting that mentions maternity or parental leave, else ''."""
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>|&nbsp;", " ", str(html or "")))
    m = LEAVE_RX.search(t)
    if not m:
        return ""
    near = t[max(0, m.start() - 60): m.end() + 80]
    wk = re.search(r"\b(\d{1,2})\s*(?:-|\s)?\+?\s*(?:weeks?|wks?)\b", near, re.I)
    mo = re.search(r"\b(\d{1,2})\s*(?:-|\s)?months?\b", near, re.I)
    paid = re.search(r"paid|fully|100\s*%", near, re.I)
    lab = ("Paid " if paid else "") + ("maternity" if m.group(1).lower() == "maternity" else "parental") + " leave"
    if wk and 1 < int(wk.group(1)) <= 52:
        lab += f" · {int(wk.group(1))} wks"
    elif mo and 0 < int(mo.group(1)) <= 12:
        lab += f" · {int(mo.group(1))} mo"
    return lab[0].upper() + lab[1:]


def get(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def classify(title):
    t = title.lower()
    if re.search(DROP, t) or not re.search(SENIOR_OK, t):
        return None
    for fam, rx in FAMILY:
        if re.search(rx, t):
            return fam
    return None


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:120]


def iso(v):
    if v in (None, ""):
        return None
    if isinstance(v, (int, float)):
        return datetime.fromtimestamp(v, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None


def money(s):
    """Parse '$120,000 - $150,000' or '$60/hr' style strings."""
    if not s:
        return 0, 0, "year"
    nums = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*\.?\d*", str(s))]
    nums = [n * 1000 if re.search(r"\d\s*k\b", str(s).lower()) and n < 1000 else n for n in nums]
    if not nums:
        return 0, 0, "year"
    unit = "hour" if re.search(r"/\s*h|hour|hr", str(s).lower()) else "year"
    return min(nums), max(nums), unit


def job(src, title, company, url, posted, jtype, lo, hi, unit, tags, logo="", lv=""):
    fam = classify(title)
    if not fam or not url or not str(url).startswith("https://") or not posted:
        return None
    return {
        "id": slug(f"{src}-{company}-{title}"),
        "title": title.strip(), "company": (company or "").strip(), "source": src,
        "url": url, "posted": posted, "family": fam,
        "type": "contract" if re.search(r"contract|freelance|temp", (jtype or "").lower()) else "full-time",
        "payMin": lo or 0, "payMax": hi or 0, "payUnit": unit or "year",
        "remoteScope": "Remote (US)", "tags": [t.replace("-", " ") for t in (tags or [])][:6], "excerpt": "",
        "logo": logo if str(logo or "").startswith("https://") else "",
        "leave": lv,
    }


def himalayas():
    out = []
    for q in ["program manager", "project manager", "chief of staff", "strategy operations", "compliance program",
              "risk management", "it audit", "governance risk compliance", "transformation"]:
        url = "https://himalayas.app/jobs/api/search?" + urllib.parse.urlencode({"q": q, "country": "US", "sort": "recent"})
        for j in get(url).get("jobs", []):
            loc = j.get("locationRestrictions") or []
            if loc and not any("united states" in str(x).lower() for x in loc):
                continue
            link = (j.get("applicationLink") or j.get("guid") or "").split("?utm_source")[0]
            per = (j.get("salaryPeriod") or "annual").lower()
            r = job("Himalayas", j.get("title", ""), j.get("companyName"), link, iso(j.get("pubDate")),
                    j.get("employmentType"), j.get("minSalary"), j.get("maxSalary"),
                    "hour" if "hour" in per else "year", j.get("categories"), j.get("companyLogo"),
                    leave((j.get("description") or "") + " " + (j.get("excerpt") or "")))
            if r:
                out.append(r)
        time.sleep(1.5)
    return out


def remotive():
    out = []
    for q in ["program manager", "chief of staff", "compliance", "operations", "risk"]:
        url = "https://remotive.com/api/remote-jobs?" + urllib.parse.urlencode({"search": q, "limit": 50})
        for j in get(url).get("jobs", []):
            loc = (j.get("candidate_required_location") or "").lower()
            if not re.search(r"usa|united states|\bus\b|americas|north america|worldwide|anywhere", loc):
                continue
            lo, hi, unit = money(j.get("salary"))
            r = job("Remotive", j.get("title", ""), j.get("company_name"), j.get("url"), iso(j.get("publication_date")),
                    j.get("job_type"), lo, hi, unit, j.get("tags"), j.get("company_logo"), leave(j.get("description")))
            if r:
                out.append(r)
        time.sleep(1.5)
    return out


def usajobs():
    email, key = os.environ.get("USAJOBS_EMAIL"), os.environ.get("USAJOBS_KEY")
    if not (email and key):
        return None
    hdr = {"Host": "data.usajobs.gov", "User-Agent": email, "Authorization-Key": key}
    out = []
    for q in ["program manager", "management analyst", "risk", "compliance", "audit", "chief of staff"]:
        url = "https://data.usajobs.gov/api/search?" + urllib.parse.urlencode(
            {"Keyword": q, "RemoteIndicator": "True", "ResultsPerPage": 100})
        data = get(url, hdr)
        for it in data.get("SearchResult", {}).get("SearchResultItems", []):
            d = it.get("MatchedObjectDescriptor", {})
            pay = (d.get("PositionRemuneration") or [{}])[0]
            unit = "hour" if pay.get("RateIntervalCode") == "PH" else "year"
            sched = ", ".join(x.get("Name", "") for x in d.get("PositionSchedule") or [])
            temp = "temporary" in sched.lower() or "temporary" in json.dumps(d.get("PositionOfferingType") or "").lower()
            # FEPLA: up to 12 weeks paid parental leave for FMLA-eligible federal staff (not temporary appointments)
            r = job("USAJobs.gov", d.get("PositionTitle", ""), d.get("OrganizationName"), (d.get("PositionURI") or "").replace(":443/", "/"),
                    iso(d.get("PublicationStartDate")), "contract" if "temporary" in sched.lower() else "full-time",
                    float(pay.get("MinimumRange") or 0), float(pay.get("MaximumRange") or 0), unit,
                    [d.get("DepartmentName", "")] if d.get("DepartmentName") else [], "",
                    "" if temp else "Paid parental leave · 12 wks (federal)")
            if r:
                out.append(r)
        time.sleep(1)
    return out


def main():
    try:
        with open(OUT) as f:
            feed = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        feed = {"jobs": []}
    have = {j["id"]: j for j in feed.get("jobs", [])}
    status = {}
    for label, fn in [("Himalayas", himalayas), ("Remotive", remotive), ("USAJobs.gov", usajobs)]:
        try:
            got = fn()
        except Exception as e:  # keep other sources running
            status[label] = f"error: {type(e).__name__}"
            continue
        if got is None:
            status[label] = "skipped: no key"
            continue
        added = 0
        for j in got:
            if j["id"] not in have:
                j["addedAt"] = NOW.strftime("%Y-%m-%dT%H:%M:%SZ")
                have[j["id"]] = j
                added += 1
            else:
                for k in ("logo", "leave"):
                    if j.get(k) and not have[j["id"]].get(k):
                        have[j["id"]][k] = j[k]
        status[label] = added
    cutoff = NOW - timedelta(days=KEEP_DAYS)
    jobs = [j for j in have.values() if datetime.fromisoformat(j["posted"].replace("Z", "+00:00")) >= cutoff]
    jobs.sort(key=lambda j: j["posted"], reverse=True)
    if jobs == feed.get("jobs") and status == feed.get("sources"):
        print("No changes; file left as is.")
        return
    feed = {"lastRefresh": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"), "sources": status, "jobs": jobs}
    with open(OUT, "w") as f:
        json.dump(feed, f, indent=1, ensure_ascii=False)
    print(json.dumps(status), len(jobs), "jobs")


if __name__ == "__main__":
    sys.exit(main())
