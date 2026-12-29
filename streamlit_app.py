import asyncio
import json
import re
from pathlib import Path

import pandas as pd
import streamlit as st

from src.services.maps_scraper import output_paths, run_scrape_workflow

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"

st.set_page_config(
    page_title="Atlas | Maps Intelligence",
    page_icon="🗺️",
    layout="wide",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
    :root { --ink:#172033; --muted:#526177; --teal:#0f766e; --blue:#2563eb; --panel:#ffffff; }
    .stApp {
      color:var(--ink);
      background:#f4f7fb;
      font-family:'Manrope',sans-serif;
    }
    [data-testid="stAppViewContainer"] { background:#f4f7fb; }
    [data-testid="stHeader"] { background:#f4f7fb; height:3.5rem; border-bottom:1px solid #e5ebf2; }
    [data-testid="stToolbar"] { right:1rem; top:.55rem; }
    [data-testid="stAppDeployButton"] { display:none !important; }
    [data-testid="stToolbar"] button {
      background:#ffffff !important; border:1px solid #dbe3ec !important;
      border-radius:10px !important; color:#334155 !important;
    }
    .block-container { max-width:1420px; padding-top:1.15rem; padding-bottom:3rem; }
    [data-testid="stSidebar"] {
      background:linear-gradient(180deg,#ffffff 0%,#f7fafc 100%);
      border-right:1px solid #dbe3ec;
    }
    [data-testid="stSidebar"] [data-testid="stSidebarContent"] { padding:1.15rem 1rem 1.5rem; }
    .sidebar-brand { display:flex; align-items:center; gap:12px; padding:4px 2px 20px; margin-bottom:20px; border-bottom:1px solid #e4eaf1; }
    .sidebar-mark { display:grid; place-items:center; flex:0 0 42px; height:42px; border-radius:14px; color:#ffffff; background:linear-gradient(145deg,#0f766e,#155e75); font-size:19px; font-weight:800; box-shadow:0 6px 14px rgba(15,118,110,.2); }
    .sidebar-brand-name { color:#172033; font-size:17px; font-weight:800; letter-spacing:-.03em; }
    .sidebar-brand-subtitle { margin-top:2px; color:#64748b; font-size:11px; letter-spacing:.08em; text-transform:uppercase; }
    .sidebar-kicker { margin:0 0 10px 1px; color:#0f766e; font:600 10px 'DM Mono',monospace; letter-spacing:.13em; text-transform:uppercase; }
    .sidebar-intro { margin:0 0 17px; color:#526177; font-size:13px; line-height:1.55; }
    .sidebar-divider { height:1px; margin:17px 0; background:#e4eaf1; }
    .sidebar-note { display:flex; gap:10px; align-items:flex-start; margin-top:18px; padding:12px; border:1px solid #d3ebe4; border-radius:13px; background:#eff9f6; color:#315d57; font-size:11px; line-height:1.5; }
    .sidebar-note-mark { color:#0f766e; font-size:15px; font-weight:800; }
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { color:#263449 !important; font-size:12px; font-weight:700; }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color:#64748b; }
    [data-testid="stSidebar"] [data-testid="stTextInput"] input { min-height:44px; border-radius:11px; }
    [data-testid="stSidebar"] [data-testid="stSlider"] { padding-top:.15rem; }
    [data-testid="stSidebar"] button[kind="primary"] {
      min-height:46px; border:0; border-radius:12px; color:#ffffff;
      background:linear-gradient(100deg,#0f766e,#0b8d85); font-weight:700;
      box-shadow:0 7px 16px rgba(15,118,110,.19);
    }
    [data-testid="stSidebar"] button[kind="primary"]:hover { background:linear-gradient(100deg,#0b665f,#08766f); }
    .hero {
      border:1px solid #c8dce5; border-radius:24px; padding:30px 34px;
      background:linear-gradient(120deg,#102f42 0%,#163052 62%,#1b3653 100%);
      box-shadow:0 16px 38px rgba(24,43,73,.13); position:relative; overflow:hidden;
      margin-bottom:22px; color:#ffffff;
    }
    .hero-topline { display:flex; justify-content:space-between; align-items:center; gap:12px; margin-bottom:26px; }
    .hero-brand { display:flex; align-items:center; color:#bfeee4; font:600 10px 'DM Mono',monospace; letter-spacing:.15em; text-transform:uppercase; }
    .hero-tag { padding:7px 10px; border:1px solid rgba(210,235,242,.23); border-radius:99px; color:#d5e5ee; background:rgba(4,20,34,.2); font:500 9px 'DM Mono',monospace; letter-spacing:.1em; }
    .hero-main { display:grid; grid-template-columns:minmax(0,1.35fr) minmax(230px,.65fr); align-items:center; gap:36px; }
    .hero-copy { position:relative; z-index:1; }
    .hero h1 { font-size:clamp(30px,4vw,46px); line-height:1.08; letter-spacing:-.045em; margin:0 0 13px; color:#ffffff; }
    .hero h1 span { color:#8cebd7; }
    .hero p { color:#d2e0e9; margin:0; max-width:650px; font-size:14px; line-height:1.7; }
    .hero-workflow { padding:17px 18px; border:1px solid rgba(204,232,235,.2); border-radius:17px; background:rgba(7,22,38,.3); }
    .hero-workflow-title { margin-bottom:12px; color:#bfeee4; font:500 9px 'DM Mono',monospace; letter-spacing:.14em; text-transform:uppercase; }
    .workflow-item { display:flex; align-items:center; gap:11px; }
    .workflow-number { display:grid; place-items:center; flex:0 0 29px; height:29px; border:1px solid rgba(140,235,215,.38); border-radius:9px; color:#8cebd7; font:500 10px 'DM Mono',monospace; }
    .workflow-name { color:#f4f8fb; font-size:12px; font-weight:700; }
    .workflow-description { margin-top:2px; color:#b9c9d5; font-size:10px; }
    .workflow-connector { height:12px; margin:0 0 0 14px; border-left:1px solid rgba(140,235,215,.35); }
    .step-row { display:flex; gap:8px; margin-top:21px; flex-wrap:wrap; }
    .step-pill { border:1px solid rgba(204,232,235,.25); border-radius:99px; padding:7px 11px; color:#e4eff3; background:rgba(4,20,34,.2); font-size:10px; }
    .step-pill b { color:#8cebd7; font:500 10px 'DM Mono',monospace; margin-right:6px; }
    @media (max-width:760px) {
      .hero { padding:24px 22px; }
      .hero-main { grid-template-columns:1fr; gap:22px; }
      .hero-topline { margin-bottom:20px; }
      .hero-workflow { max-width:420px; }
    }
    .section-label { color:#46566e; font:600 11px 'DM Mono',monospace; letter-spacing:.12em; text-transform:uppercase; }
    .live-pulse { display:inline-block; width:8px; height:8px; border-radius:50%; background:#36c9a7; margin-right:8px; box-shadow:0 0 0 0 rgba(54,201,167,.5); animation:pulse 1.7s infinite; }
    @keyframes pulse { 70% { box-shadow:0 0 0 10px rgba(54,201,167,0); } 100% { box-shadow:0 0 0 0 rgba(54,201,167,0); } }
    [data-testid="stMarkdownContainer"] { color:#263449; }
    [data-testid="stMarkdownContainer"] h2,
    [data-testid="stMarkdownContainer"] h3,
    [data-testid="stMarkdownContainer"] h4 { color:#172033; }
    [data-testid="stCaptionContainer"] { color:#526177; }
    [data-testid="stWidgetLabel"] p,
    [data-testid="stCheckbox"] label p,
    [data-testid="stRadio"] label p { color:#263449 !important; font-weight:600; }
    [data-baseweb="input"] > div,
    [data-baseweb="textarea"] > div,
    [data-baseweb="select"] > div { background:#ffffff !important; border-color:#bdc9d8 !important; }
    [data-baseweb="input"] input,
    [data-baseweb="textarea"] textarea,
    [data-baseweb="select"] *,
    [data-testid="stNumberInput"] input { color:#172033 !important; }
    input::placeholder,
    textarea::placeholder { color:#68778c !important; opacity:1; }
    [data-testid="stMetric"] { background:#ffffff; border:1px solid #dbe3ec; padding:17px 19px; border-radius:16px; box-shadow:0 5px 16px rgba(24,43,73,.045); }
    [data-testid="stMetricLabel"] { color:#526177 !important; }
    [data-testid="stMetricValue"] { color:#172033; }
    div[data-testid="stProgressBar"] > div > div { background:linear-gradient(90deg,#0f9f8b,#3b82f6); }
    .scrape-status { padding:11px 14px; border-radius:12px; border:1px solid #b8e4da; background:#e9f8f4; color:#164e48; }
    div[data-testid="stDataFrame"] { background:#ffffff; border:1px solid #dbe3ec; border-radius:14px; overflow:hidden; }
    a { color:#0f766e; }
    [data-testid="stDownloadButton"] button { border-color:#b8c5d5; color:#172033; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
      <div class="hero-topline">
        <div class="hero-brand"><span class="live-pulse"></span>Atlas / places intelligence</div>
        <div class="hero-tag">LOCAL DISCOVERY WORKSPACE</div>
      </div>
      <div class="hero-main">
        <div class="hero-copy">
          <h1>Find local places.<br><span>Turn results into insight.</span></h1>
          <p>Search Google Maps, enrich listings in parallel, then filter, preview and export the details that matter.</p>
          <div class="step-row">
            <div class="step-pill"><b>01</b> DISCOVER</div>
            <div class="step-pill"><b>02</b> ENRICH</div>
            <div class="step-pill"><b>03</b> EXPLORE & EXPORT</div>
          </div>
        </div>
        <div class="hero-workflow">
          <div class="hero-workflow-title">Two-stage workflow</div>
          <div class="workflow-item">
            <span class="workflow-number">01</span>
            <div><div class="workflow-name">Discover places</div><div class="workflow-description">Find matches by keyword and area</div></div>
          </div>
          <div class="workflow-connector"></div>
          <div class="workflow-item">
            <span class="workflow-number">02</span>
            <div><div class="workflow-name">Enrich listings</div><div class="workflow-description">Collect selected details in parallel</div></div>
          </div>
        </div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
          <div class="sidebar-mark">A</div>
          <div><div class="sidebar-brand-name">Atlas</div><div class="sidebar-brand-subtitle">Maps intelligence</div></div>
        </div>
        <div class="sidebar-kicker">01 / Search setup</div>
        <p class="sidebar-intro">Choose a search and set how many places to collect.</p>
        """,
        unsafe_allow_html=True,
    )
    query = st.text_input(
        "What are you looking for?",
        value="medical 201309",
        placeholder="e.g. coffee shops in Noida",
        help="Enter a place, category, or location.",
    )
    st.markdown(
        '<div class="sidebar-divider"></div><div class="sidebar-kicker">02 / Detail capture</div>',
        unsafe_allow_html=True,
    )
    max_results = st.slider("Maximum places", min_value=10, max_value=500, value=120, step=10)
    concurrency = st.slider(
        "Parallel detail workers",
        min_value=1,
        max_value=5,
        value=3,
        help="Detail pages are processed concurrently after search results are saved.",
    )
    start_scrape = st.button(
        "Start two-stage scrape",
        type="primary",
        width="stretch",
    )
    st.markdown(
        """
        <div class="sidebar-note">
          <span class="sidebar-note-mark">↳</span>
          <span>Search results and selected place details are saved in the project data folder. Filter and export them from the dashboard.</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

results_path, details_path = output_paths(query, DATA_DIR)
search_results: list[dict[str, str]] = []
detail_results: list[dict[str, str]] = []

if results_path.exists():
    try:
        saved_search = json.loads(results_path.read_text(encoding="utf-8"))
        search_results = saved_search.get("results", [])
    except (OSError, json.JSONDecodeError) as error:
        st.error(f"Could not load saved search results: {error}")

if details_path.exists():
    try:
        saved_details = json.loads(details_path.read_text(encoding="utf-8"))
        if isinstance(saved_details, list):
            detail_results = saved_details
    except (OSError, json.JSONDecodeError) as error:
        st.error(f"Could not load saved place details: {error}")

if start_scrape:
    if not query.strip():
        st.error("Enter a search keyword before starting.")
    else:
        progress = st.progress(0.0)
        status_text = st.empty()
        status = st.status("Preparing the two-stage workflow…", expanded=True)

        def update_progress(stage: str, fraction: float, message: str) -> None:
            progress.progress(fraction)
            label = "01 / DISCOVER" if stage == "search" else "02 / ENRICH"
            status_text.markdown(
                f'<div class="scrape-status"><span class="live-pulse"></span>'
                f'<span class="section-label">{label}</span> &nbsp; {message}</div>',
                unsafe_allow_html=True,
            )
            status.update(label=message, state="running")

        try:
            with status:
                scrape_output = asyncio.run(
                    run_scrape_workflow(
                        query=query.strip(),
                        max_results=max_results,
                        concurrency=concurrency,
                        data_dir=DATA_DIR,
                        on_progress=update_progress,
                    )
                )
            search_results = scrape_output["results"]
            detail_results = scrape_output["details"]
            if scrape_output["errors"]:
                st.warning(
                    f"{len(scrape_output['errors'])} detail page(s) had loading errors; "
                    "their unavailable values are saved as `na`."
                )
            status.update(label="Scrape complete", state="complete", expanded=False)
            progress.progress(1.0)
            status_text.success(
                f"Completed {len(search_results)} places. "
                f"Files: {scrape_output['results_path'].name} and {scrape_output['details_path'].name}"
            )
        except Exception as error:
            status.update(label="Scrape failed", state="error", expanded=True)
            st.exception(error)

if search_results:
    merged_rows = []
    for index, result in enumerate(search_results):
        detail = detail_results[index] if index < len(detail_results) else {}
        merged_rows.append({**result, **detail})
    frame = pd.DataFrame(merged_rows)

    st.markdown('<div class="section-label">Live dataset / explore</div>', unsafe_allow_html=True)
    total_places = len(frame)
    rated_count = int((frame.get("rating", pd.Series(dtype=str)) != "na").sum())
    phone_count = int((frame.get("phone", pd.Series(dtype=str)) != "na").sum())
    website_count = int((frame.get("website", pd.Series(dtype=str)) != "na").sum())
    metrics = st.columns(4)
    metrics[0].metric("Places found", f"{total_places:,}")
    metrics[1].metric("With a rating", f"{rated_count:,}")
    metrics[2].metric("Phone numbers", f"{phone_count:,}")
    metrics[3].metric("Websites", f"{website_count:,}")

    with st.container(border=True):
        st.markdown("#### Refine your results")
        controls = st.columns([2, 1, 1, 1])
        text_filter = controls[0].text_input(
            "Search names or addresses",
            placeholder="Type to filter the table…",
        ).strip().lower()
        minimum_rating = controls[1].selectbox(
            "Minimum rating",
            options=["Any", "3+", "4+", "4.5+"],
            index=0,
        )
        require_phone = controls[2].checkbox("Has phone")
        require_website = controls[3].checkbox("Has website")

    filtered = frame.copy()
    if text_filter:
        searchable = (
            filtered.get("name", "").fillna("").astype(str)
            + " "
            + filtered.get("address", "").fillna("").astype(str)
        ).str.lower()
        filtered = filtered[searchable.str.contains(text_filter, regex=False)]
    if minimum_rating != "Any":
        threshold = float(minimum_rating.rstrip("+"))
        numeric_rating = pd.to_numeric(filtered["rating"].replace("na", pd.NA), errors="coerce")
        filtered = filtered[numeric_rating >= threshold]
    if require_phone:
        filtered = filtered[filtered["phone"].ne("na")]
    if require_website:
        filtered = filtered[filtered["website"].ne("na")]

    sort_choice = st.selectbox("Sort by", ["Rating: high to low", "Name: A to Z", "Name: Z to A"])
    if sort_choice == "Name: A to Z":
        filtered = filtered.sort_values("name", ascending=True, na_position="last")
    elif sort_choice == "Name: Z to A":
        filtered = filtered.sort_values("name", ascending=False, na_position="last")
    else:
        filtered["_rating_sort"] = pd.to_numeric(
            filtered["rating"].replace("na", pd.NA),
            errors="coerce",
        )
        filtered = filtered.sort_values("_rating_sort", ascending=False, na_position="last")

    st.caption(f"Showing {len(filtered):,} of {total_places:,} places")
    display_columns = [
        column
        for column in (
            "name",
            "rating",
            "address",
            "opening_time",
            "phone",
            "coordinate",
            "direction",
            "website",
        )
        if column in filtered.columns
    ]
    display_frame = filtered[display_columns].replace("na", "")
    st.dataframe(
        display_frame,
        width="stretch",
        hide_index=True,
        column_config={
            "direction": st.column_config.LinkColumn("Directions", display_text="Open route"),
            "website": st.column_config.LinkColumn("Website", display_text="Open website"),
        },
    )

    left, right = st.columns([1.3, 1])
    with left:
        coordinates = filtered.get("coordinate", pd.Series(dtype=str)).fillna("")
        coords = coordinates.str.extract(r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$")
        map_frame = pd.DataFrame({"lat": pd.to_numeric(coords[0], errors="coerce"),
                                  "lon": pd.to_numeric(coords[1], errors="coerce")}).dropna()
        st.markdown("#### Place map")
        if not map_frame.empty:
            st.map(map_frame, width="stretch")
        else:
            st.info("No coordinates are available for the current filter.")
    with right:
        st.markdown("#### Export filtered data")
        export_rows = filtered[display_columns].fillna("na")
        st.download_button(
            "Download CSV",
            data=export_rows.to_csv(index=False).encode("utf-8"),
            file_name=f"{results_path.stem}_filtered.csv",
            mime="text/csv",
            width="stretch",
        )
        st.download_button(
            "Download JSON",
            data=json.dumps(export_rows.to_dict(orient="records"), ensure_ascii=False, indent=2),
            file_name=f"{results_path.stem}_filtered.json",
            mime="application/json",
            width="stretch",
        )
        st.caption(f"Search results: `{results_path.name}`")
        st.caption(f"Selected details: `{details_path.name}`")
elif not start_scrape:
    st.info("Enter a keyword and start the workflow, or load a query with saved result files.")
