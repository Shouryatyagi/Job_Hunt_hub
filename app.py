import streamlit as st, pandas as pd, json, os, csv
from pathlib import Path
from engine import init_db, run_all, fetch_jobs, fetch_runs, load_companies, update_job, COMPANIES

st.set_page_config(page_title="Job Hunt Hub",page_icon="💼",layout="wide")
init_db()
st.title("💼 Job Hunt Hub")
st.caption("A personal job-search command center for your company shortlist.")

cfg_path=Path("data/settings.json")
defaults={"role_keywords":"Java, Spring Boot, Backend, Software Engineer, SDE, Full Stack, Developer",
          "india_only":True,"delay_seconds":1.0}
if cfg_path.exists():
    try: defaults.update(json.loads(cfg_path.read_text(encoding="utf-8")))
    except: pass

with st.sidebar:
    st.header("Matching preferences")
    roles=st.text_area("Role / skill keywords (comma-separated)",defaults["role_keywords"],height=100)
    india=st.checkbox("Prefer India-based roles",value=defaults["india_only"])
    delay=st.slider("Delay between company checks (seconds)",0.5,4.0,float(defaults["delay_seconds"]),0.5)
    if st.button("Save preferences",use_container_width=True):
        defaults.update({"role_keywords":roles,"india_only":india,"delay_seconds":delay})
        cfg_path.write_text(json.dumps(defaults,indent=2),encoding="utf-8")
        st.success("Preferences saved.")

sources=load_companies()
jobs=fetch_jobs()
runs=fetch_runs()
col1,col2,col3,col4=st.columns(4)
col1.metric("Company sources",len(sources))
col2.metric("Active openings",len(jobs))
col3.metric("High match (60+)",sum(1 for j in jobs if j["match_score"]>=60))
col4.metric("Sources checked",len(set(r["company"] for r in runs)))

st.subheader("Collect latest openings")
pbar=st.progress(0)
statusbox=st.empty()
def progress(i,total,name):
    pbar.progress(i/total)
    statusbox.caption(f"Checking {i}/{total}: {name}")
if st.button("🔄 Scan all enabled companies",type="primary"):
    with st.spinner("Collecting public listings. This may take several minutes..."):
        results=run_all(defaults,progress)
    pbar.progress(1)
    statusbox.success(f"Scan complete. {sum(x[1] for x in results)} job records collected across {len(results)} sources.")
    st.rerun()

st.subheader("Job openings")
df=pd.DataFrame(fetch_jobs())
if df.empty:
    st.info("No scan has been run yet. Select **Scan all enabled companies** above.")
else:
    f1,f2,f3,f4=st.columns(4)
    company_opts=["All"]+sorted(df.company.dropna().unique().tolist())
    companies_sel=f1.selectbox("Company",company_opts)
    keyword=f2.text_input("Search title / skills")
    loc=f3.text_input("Location contains")
    minscore=f4.selectbox("Match score",["All","40+","60+","80+"])
    view=df.copy()
    if companies_sel!="All": view=view[view.company==companies_sel]
    if keyword:
        view=view[view.title.str.contains(keyword,case=False,na=False)|view.description.str.contains(keyword,case=False,na=False)]
    if loc: view=view[view.location.str.contains(loc,case=False,na=False)]
    if minscore!="All": view=view[view.match_score>=int(minscore[:-1])]
    st.caption(f"{len(view)} openings match the filters.")
    showcols=["match_score","company","title","location","posted_date","ats","status","job_url"]
    view=view[showcols].rename(columns={"match_score":"Match","company":"Company","title":"Job title","location":"Location","posted_date":"Posted","ats":"Platform","status":"Application status","job_url":"Apply"})
    st.dataframe(view,use_container_width=True,hide_index=True,column_config={"Apply":st.column_config.LinkColumn("Apply",display_text="Open job")})
    st.download_button("Download filtered openings (CSV)",view.to_csv(index=False).encode("utf-8"),"job_openings.csv","text/csv")

    st.subheader("Application tracker")
    choices=df[["job_key","company","title","status","notes"]].copy()
    choices["label"]=choices["company"]+" — "+choices["title"]
    selected=st.selectbox("Choose a job to update",choices.index,format_func=lambda x: choices.loc[x,"label"])
    row=choices.loc[selected]
    a,b=st.columns(2)
    newstatus=a.selectbox("Status",["New","To Review","Saved","Applied","OA","Interview","Rejected","Closed"],index=["New","To Review","Saved","Applied","OA","Interview","Rejected","Closed"].index(row["status"]) if row["status"] in ["New","To Review","Saved","Applied","OA","Interview","Rejected","Closed"] else 0)
    notes=b.text_input("Notes",value=row["notes"] or "")
    if st.button("Save job status"):
        update_job(row["job_key"],newstatus,notes)
        st.success("Job tracker updated.")
        st.rerun()

st.subheader("Source health")
if runs:
    rd=pd.DataFrame(runs)
    latest=rd.drop_duplicates("company",keep="first")[["company","ats","checked_at","result_count","status"]]
    st.dataframe(latest.rename(columns={"company":"Company","ats":"Platform","checked_at":"Last checked","result_count":"Jobs found","status":"Result"}),use_container_width=True,hide_index=True)
else:
    st.caption("Source health appears after the first scan.")

with st.expander("Manage company sources"):
    st.write("Edit `data/companies.csv` to add, remove, enable or disable career pages. Blank source URLs are skipped and flagged.")
    st.dataframe(pd.DataFrame(sources),use_container_width=True,hide_index=True)
    st.download_button("Download source list",pd.DataFrame(sources).to_csv(index=False).encode("utf-8"),"companies.csv","text/csv")

st.caption("Respect each site's terms, robots.txt, rate limits and access controls. This app does not bypass logins, CAPTCHAs or anti-bot protections. Results are best-effort; always verify details on the employer's own job page.")
