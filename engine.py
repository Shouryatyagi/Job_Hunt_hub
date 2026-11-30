from __future__ import annotations
import csv, hashlib, json, re, time, sqlite3, traceback
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, urljoin
import requests
from bs4 import BeautifulSoup

DB = Path("data/job_hunt_hub.sqlite3")
COMPANIES = Path("data/companies.csv")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": UA, "Accept": "application/json,text/html,*/*"})

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def clean(v):
    return re.sub(r"\s+", " ", str(v or "")).strip()

def canonical(u):
    return (u or "").split("#")[0].rstrip("/")

def ats_for(url):
    h=urlparse(url).netloc.lower()
    if "greenhouse.io" in h: return "Greenhouse"
    if "lever.co" in h: return "Lever"
    if "ashbyhq.com" in h: return "Ashby"
    if "myworkdayjobs.com" in h or "wd" in h and "workday" in h: return "Workday"
    if "eightfold.ai" in h: return "Eightfold"
    if "oraclecloud.com" in h: return "Oracle Recruiting"
    if "darwinbox" in h: return "Darwinbox"
    if "smartrecruiters.com" in h: return "SmartRecruiters"
    if "turbohire.co" in h: return "TurboHire"
    if "jobs.lever.co" in h: return "Lever"
    if "workable.com" in h: return "Workable"
    if "recruitee.com" in h: return "Recruitee"
    return "Custom career site"

def company_slug(url):
    p=urlparse(url)
    path=[x for x in p.path.split("/") if x]
    return path[0] if path else ""

def init_db():
    DB.parent.mkdir(exist_ok=True)
    with sqlite3.connect(DB) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS jobs(
          job_key TEXT PRIMARY KEY, company TEXT, title TEXT, location TEXT,
          employment_type TEXT, experience TEXT, posted_date TEXT, description TEXT,
          job_url TEXT, source_url TEXT, ats TEXT, first_seen TEXT, last_seen TEXT,
          status TEXT DEFAULT 'New', notes TEXT DEFAULT '', active INTEGER DEFAULT 1,
          match_score INTEGER DEFAULT 0, match_reason TEXT DEFAULT '')""")
        c.execute("""CREATE TABLE IF NOT EXISTS runs(
          id INTEGER PRIMARY KEY AUTOINCREMENT, company TEXT, source_url TEXT,
          ats TEXT, checked_at TEXT, result_count INTEGER, status TEXT, detail TEXT)""")
        c.commit()

def load_companies():
    with COMPANIES.open(newline="",encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f) if r.get("enabled","true").lower() not in ("false","0","no")]

def normalize_job(company, title, location="", url="", posted="", desc="", source="", emp="", exp=""):
    title, url = clean(title), canonical(url)
    if not title or not url or not url.startswith("http"): return None
    key=hashlib.sha256(url.lower().encode()).hexdigest()
    return {"job_key":key,"company":company,"title":title,"location":clean(location),
      "employment_type":clean(emp),"experience":clean(exp),"posted_date":clean(posted),
      "description":clean(BeautifulSoup(str(desc),"html.parser").get_text(" "))[:12000],
      "job_url":url,"source_url":source,"ats":ats_for(source),
      "first_seen":now(),"last_seen":now()}

def get_json(url):
    r=SESSION.get(url,timeout=25); r.raise_for_status(); return r.json()

def scrape_greenhouse(company,url):
    slug=company_slug(url)
    data=get_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")
    out=[]
    for j in data.get("jobs",[]):
        x=normalize_job(company,j.get("title"),(j.get("location") or {}).get("name"),
          j.get("absolute_url"),j.get("updated_at"),j.get("content",""),url)
        if x: out.append(x)
    return out

def scrape_lever(company,url):
    slug=company_slug(url)
    data=get_json(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    out=[]
    for j in data if isinstance(data,list) else []:
        cats=j.get("categories") or {}
        x=normalize_job(company,j.get("text"),cats.get("location"),j.get("hostedUrl"),
          j.get("createdAt"),j.get("descriptionPlain") or j.get("description",""),url,
          cats.get("commitment",""),cats.get("team",""))
        if x: out.append(x)
    return out

def scrape_ashby(company,url):
    slug=company_slug(url)
    data=get_json(f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true")
    out=[]
    for j in data.get("jobs",[]):
        x=normalize_job(company,j.get("title"),j.get("location"),j.get("jobUrl"),
          j.get("publishedAt"),j.get("descriptionPlain",""),url,j.get("employmentType",""),"")
        if x: out.append(x)
    return out

def scrape_smartrecruiters(company,url):
    slug=company_slug(url)
    data=get_json(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit=100")
    out=[]
    for j in data.get("content",[]):
        loc=j.get("location") or {}
        locs=", ".join(filter(None,[loc.get("city"),loc.get("region"),loc.get("country")]))
        x=normalize_job(company,j.get("name"),locs,j.get("ref"),j.get("releasedDate"),"",url,
          (j.get("type") or {}).get("label",""),"")
        if x: out.append(x)
    return out

def scrape_workable(company,url):
    slug=company_slug(url)
    data=get_json(f"https://apply.workable.com/api/v3/accounts/{slug}/jobs")
    out=[]
    for j in data if isinstance(data,list) else data.get("results",[]):
        loc=j.get("location") or {}
        locs=", ".join(filter(None,[loc.get("city"),loc.get("region"),loc.get("country")]))
        link=j.get("url") or urljoin(url,j.get("shortcode",""))
        x=normalize_job(company,j.get("title"),locs,link,j.get("created_at"),j.get("description",""),url,j.get("employment_type",""),"")
        if x: out.append(x)
    return out

def parse_jobposting(company,soup,source):
    out=[]
    def walk(obj):
        if isinstance(obj,list):
            for z in obj: walk(z)
        elif isinstance(obj,dict):
            typ=obj.get("@type",[])
            if typ=="JobPosting" or (isinstance(typ,list) and "JobPosting" in typ):
                loc=obj.get("jobLocation") or {}
                if isinstance(loc,list): loc=loc[0] if loc else {}
                addr=loc.get("address",{}) if isinstance(loc,dict) else {}
                if isinstance(addr,list): addr=addr[0] if addr else {}
                locstr=", ".join(filter(None,[addr.get("addressLocality"),addr.get("addressRegion"),addr.get("addressCountry")])) if isinstance(addr,dict) else ""
                org=obj.get("hiringOrganization") or {}
                title=obj.get("title")
                link=obj.get("url") or source
                x=normalize_job(company,title,locstr,urljoin(source,link),obj.get("datePosted"),
                    obj.get("description",""),source,obj.get("employmentType",""),"")
                if x: out.append(x)
            for v in obj.values():
                if isinstance(v,(dict,list)): walk(v)
    for tag in soup.select('script[type="application/ld+json"]'):
        try: walk(json.loads(tag.string or tag.get_text()))
        except Exception: pass
    return out

def scrape_browser_generic(company,url):
    # Browser rendering catches client-side listings on many custom/ATS portals.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        page=browser.new_page(user_agent=UA)
        page.goto(url,wait_until="domcontentloaded",timeout=45000)
        page.wait_for_timeout(1800)
        # Scroll a few times to reveal lazy-loaded listing cards.
        for _ in range(3):
            page.mouse.wheel(0,1800); page.wait_for_timeout(650)
        html=page.content()
        browser.close()
    soup=BeautifulSoup(html,"html.parser")
    found=parse_jobposting(company,soup,url)
    if found: return found
    # Heuristic fallback: job-looking anchors only; marked as lower-confidence by ATS label.
    terms=re.compile(r"(software|engineer|developer|backend|back.?end|full.?stack|SDE|programmer|technology|QA|quality|data|security)",re.I)
    out=[]; seen=set()
    for a in soup.select("a[href]"):
        title=clean(a.get_text(" ",strip=True)); href=urljoin(url,a.get("href",""))
        if not title or len(title)>150 or not terms.search(title) or href in seen: continue
        if any(x in href.lower() for x in ["linkedin.com","facebook.com","instagram.com","mailto:","javascript:"]): continue
        seen.add(href)
        x=normalize_job(company,title,"",href,"","",url)
        if x: out.append(x)
    return out

def scrape_one(company,url):
    if not url: return [],"Missing URL"
    ats=ats_for(url)
    try:
        if ats=="Greenhouse": jobs=scrape_greenhouse(company,url)
        elif ats=="Lever": jobs=scrape_lever(company,url)
        elif ats=="Ashby": jobs=scrape_ashby(company,url)
        elif ats=="SmartRecruiters": jobs=scrape_smartrecruiters(company,url)
        elif ats=="Workable": jobs=scrape_workable(company,url)
        else: jobs=scrape_browser_generic(company,url)
        return jobs,f"Success: {len(jobs)} jobs via {ats}"
    except Exception as e:
        # Fallback to browser-rendered extraction if API adapter fails.
        try:
            jobs=scrape_browser_generic(company,url)
            return jobs,f"Fallback: {len(jobs)} jobs via browser ({ats}); API issue: {type(e).__name__}"
        except Exception as e2:
            return [],f"Failed ({ats}): {type(e2).__name__}: {str(e2)[:220]}"

def score_job(job, config):
    title=(job.get("title","")+" "+job.get("description","")).lower()
    loc=job.get("location","").lower()
    score=0; why=[]
    role_terms=[x.strip().lower() for x in config.get("role_keywords","Java, Spring Boot, Backend, Software Engineer, SDE, Full Stack, Developer").split(",") if x.strip()]
    for term in role_terms:
        if term in title:
            score+=12; why.append(term); break
    if any(x in title for x in ["senior","staff","principal","lead","manager","director"]):
        score-=35; why.append("senior-level title")
    if any(x in title for x in ["intern","internship","trainee","graduate","new grad","entry level","associate"]):
        score+=8; why.append("early-career signal")
    exp_terms=["0-2 years","0 to 2 years","1-2 years","1 to 2 years","0-1 years","fresher","entry level","early career","new grad"]
    if any(x in title for x in exp_terms) or any(x in job.get("description","").lower() for x in exp_terms):
        score+=15; why.append("0–2 years / entry-level signal")
    if config.get("india_only",True):
        if any(x in loc for x in ["india","bengaluru","bangalore","hyderabad","noida","gurugram","gurgaon","pune","mumbai","chennai","delhi"]):
            score+=10; why.append("India location")
        elif loc:
            score-=15
    return max(0,min(100,score)),", ".join(why) or "Needs manual review"

def save_run(company,url,jobs,status):
    init_db()
    with sqlite3.connect(DB) as c:
        for j in jobs:
            c.execute("""INSERT INTO jobs(job_key,company,title,location,employment_type,experience,posted_date,description,job_url,source_url,ats,first_seen,last_seen,match_score,match_reason)
            VALUES(:job_key,:company,:title,:location,:employment_type,:experience,:posted_date,:description,:job_url,:source_url,:ats,:first_seen,:last_seen,:match_score,:match_reason)
            ON CONFLICT(job_key) DO UPDATE SET title=excluded.title,location=excluded.location,posted_date=excluded.posted_date,description=excluded.description,last_seen=excluded.last_seen,active=1,ats=excluded.ats""",j)
        c.execute("INSERT INTO runs(company,source_url,ats,checked_at,result_count,status,detail) VALUES(?,?,?,?,?,?,?)",
          (company,url,ats_for(url),now(),len(jobs),status,status))
        c.commit()

def run_all(config=None, progress=None):
    init_db(); config=config or {}
    results=[]
    items=load_companies()
    for i,item in enumerate(items,1):
        company,url=item["company"],item["url"]
        if progress: progress(i,len(items),company)
        jobs,status=scrape_one(company,url)
        for j in jobs:
            j["match_score"],j["match_reason"]=score_job(j,config)
        save_run(company,url,jobs,status)
        results.append((company,len(jobs),status))
        time.sleep(float(config.get("delay_seconds",1.0)))
    return results

def fetch_jobs():
    init_db()
    with sqlite3.connect(DB) as c:
        c.row_factory=sqlite3.Row
        return [dict(x) for x in c.execute("SELECT * FROM jobs WHERE active=1 ORDER BY match_score DESC,last_seen DESC").fetchall()]

def fetch_runs():
    init_db()
    with sqlite3.connect(DB) as c:
        c.row_factory=sqlite3.Row
        return [dict(x) for x in c.execute("SELECT * FROM runs ORDER BY id DESC").fetchall()]

def update_job(job_key,status=None,notes=None):
    init_db()
    with sqlite3.connect(DB) as c:
        if status is not None: c.execute("UPDATE jobs SET status=? WHERE job_key=?",(status,job_key))
        if notes is not None: c.execute("UPDATE jobs SET notes=? WHERE job_key=?",(notes,job_key))
        c.commit()
