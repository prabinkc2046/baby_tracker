import streamlit as st
import pandas as pd
import plotly.express as px
import random
import uuid

import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from threading import RLock


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Baby Tracker",
    page_icon="👶",
    layout="centered",
    initial_sidebar_state="collapsed"
)


# ==========================================
# SETTINGS
# ==========================================


UTC = timezone.utc

# Automatically detect the phone's timezone.
TIMEZONE = ZoneInfo(
    getattr(st.context, "timezone", None) or "UTC"
)

COLUMNS = ["ID", "Timestamp", "Activity"]

METHODS = ["Bottle", "Breast"]
FEEDS = [*METHODS, "Feed"]
LABELS = {"Bottle": "Bottle fed", "Breast": "Breast fed", "Feed": "Feed · Unspecified",
          "Pee": "Pee", "Poo": "Poo"}
ACTIVITY_ICONS = {
    "Bottle": "🍼", "Breast": "🤱",
    "Feed": "🥛",
    "Pee": "💧",
    "Poo": "💩"
}

ACTIVITY_COLORS = {
    "Bottle": "#7156CF", "Breast": "#138574",
    "Feed": "#8275E8",
    "Pee": "#55B9E8",
    "Poo": "#E8A65B"
}


# ==========================================
# CUSTOM CSS
# ==========================================
# Colours come from CSS variables so the app
# looks right in both light and dark mode
# (handy for night feeds).

st.markdown(
    """
    <style>

    :root {
        --bt-card: #FFFFFF;
        --bt-soft: #F1EEFC;
        --bt-border: #ECE8F8;
        --bt-text: #2B2640;
        --bt-muted: #7B7693;
        --bt-accent: #554CA5;
        --bt-shadow: 0 2px 10px rgba(60, 50, 120, 0.06);
    }

    @media (prefers-color-scheme: dark) {
        :root {
            --bt-card: #1F1C30;
            --bt-soft: #1A1728;
            --bt-border: #2E2A45;
            --bt-text: #EEEBFA;
            --bt-muted: #9A95B5;
            --bt-accent: #B7A9FF;
            --bt-shadow: none;
        }
    }

    /* ---------- layout ---------- */

    .block-container {
        max-width: 700px;
        padding-top: 2.2rem;
        padding-bottom: calc(3rem + env(safe-area-inset-bottom));
    }

    footer {
        visibility: hidden;
    }

    /* ---------- header ---------- */

    .app-header {
        text-align: center;
        margin-bottom: 6px;
    }

    .app-title {
        font-size: 30px;
        font-weight: 800;
        letter-spacing: -0.02em;
        line-height: 1.15;
        color: var(--bt-accent);
    }

    .app-subtitle {
        font-size: 14px;
        color: var(--bt-muted);
        margin-top: 4px;
    }

    /* ---------- tabs (segmented control) ---------- */

    div[data-testid="stTabs"] [data-baseweb="tab-list"] {
        gap: 4px;
        padding: 4px;
        background: var(--bt-soft);
        border: 1px solid var(--bt-border);
        border-radius: 14px;
    }

    div[data-testid="stTabs"] [data-baseweb="tab"] {
        flex: 1;
        justify-content: center;
        height: 40px;
        padding: 0 8px;
        border-radius: 10px;
        color: var(--bt-muted);
        font-weight: 600;
    }

    div[data-testid="stTabs"] [aria-selected="true"] {
        background: var(--bt-card);
        color: var(--bt-accent);
        box-shadow: var(--bt-shadow);
    }

    div[data-testid="stTabs"] [data-baseweb="tab-highlight"],
    div[data-testid="stTabs"] [data-baseweb="tab-border"] {
        display: none;
    }

    div[data-testid="stTabs"] [data-baseweb="tab-panel"] {
        padding-top: 1.1rem;
    }

    /* ---------- hero card ---------- */

    .hero {
        position: relative;
        overflow: hidden;
        text-align: center;
        color: #FFFFFF;
        padding: 26px 18px 24px;
        border-radius: 26px;
        background: linear-gradient(135deg, #6E5CE6 0%, #9F8BF3 100%);
        box-shadow: 0 14px 30px rgba(108, 92, 230, 0.28);
    }

    .hero::before,
    .hero::after {
        content: "";
        position: absolute;
        border-radius: 50%;
        background: rgba(255, 255, 255, 0.10);
    }

    .hero::before {
        width: 180px;
        height: 180px;
        top: -70px;
        right: -50px;
    }

    .hero::after {
        width: 120px;
        height: 120px;
        bottom: -50px;
        left: -30px;
    }

    .hero > * {
        position: relative;
    }

    .hero-pill {
        display: inline-block;
        padding: 5px 12px;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.18);
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
    }

    .hero-main {
        font-size: clamp(32px, 9vw, 46px);
        font-weight: 800;
        letter-spacing: -0.02em;
        margin: 10px 0 4px;
    }

    .hero-sub {
        font-size: 14px;
        opacity: 0.92;
    }

    /* ---------- action buttons ---------- */

    div[data-testid="stButton"] button {
        border-radius: 18px;
        transition: transform 0.12s ease, filter 0.12s ease;
    }

    div[data-testid="stButton"] button:active {
        transform: scale(0.98);
    }

    .st-key-btn_bottle button, .st-key-btn_breast button {
        min-height: 68px;
        border: none;
        background: linear-gradient(135deg,#6544BC,#795DCE);
        box-shadow: 0 5px 14px #57399126;
    }
    .st-key-btn_breast button {
        background: linear-gradient(135deg,#076B61,#14816F);
    }
    .st-key-btn_bottle button p, .st-key-btn_breast button p {
        font-size: clamp(14px,4vw,18px);
        font-weight: 700;
        color: white;
    }
    .tint-bottle { background: #8061E525; }
    .tint-breast { background: #13857425; }

    .st-key-btn_pee button,
    .st-key-btn_poo button {
        min-height: 62px;
        color: var(--bt-text);
    }

    .st-key-btn_pee button {
        background: rgba(85, 185, 232, 0.13);
        border: 1px solid rgba(85, 185, 232, 0.40);
    }

    .st-key-btn_poo button {
        background: rgba(232, 166, 91, 0.14);
        border: 1px solid rgba(232, 166, 91, 0.45);
    }

    .st-key-btn_pee button p,
    .st-key-btn_poo button p {
        font-size: 18px;
        font-weight: 600;
        color: var(--bt-text);
    }

    .st-key-btn_undo button {
        min-height: 38px;
        color: var(--bt-muted);
    }

    .st-key-btn_undo button p {
        font-size: 14px;
    }

    /* ---------- section headings ---------- */

    .section {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        margin: 22px 2px 10px;
    }

    .section-title {
        font-size: 18px;
        font-weight: 700;
        color: var(--bt-text);
    }

    .section-aside {
        font-size: 13px;
        color: var(--bt-muted);
    }

    /* ---------- icon bubbles ---------- */

    .icon-bubble {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        width: 40px;
        height: 40px;
        border-radius: 14px;
        font-size: 20px;
    }

    .tint-feed {
        background: rgba(130, 117, 232, 0.16);
    }

    .tint-pee {
        background: rgba(85, 185, 232, 0.16);
    }

    .tint-poo {
        background: rgba(232, 166, 91, 0.18);
    }

    /* ---------- today's stats ---------- */

    .stats {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 10px;
    }

    .stat {
        text-align: center;
        padding: 14px 6px;
        background: var(--bt-card);
        border: 1px solid var(--bt-border);
        border-radius: 18px;
        box-shadow: var(--bt-shadow);
    }

    .stat-value {
        font-size: 28px;
        font-weight: 800;
        line-height: 1.1;
        margin-top: 8px;
        color: var(--bt-text);
    }

    .stat-label {
        font-size: 12px;
        font-weight: 600;
        color: var(--bt-muted);
    }

    /* ---------- last pee / last poo ---------- */

    .last-grid {
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 10px;
        margin-top: 10px;
    }

    .last-card {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 12px;
        background: var(--bt-card);
        border: 1px solid var(--bt-border);
        border-radius: 16px;
        box-shadow: var(--bt-shadow);
    }

    .last-label {
        font-size: 12px;
        color: var(--bt-muted);
    }

    .last-value {
        font-size: 14px;
        font-weight: 700;
        color: var(--bt-text);
    }

    /* ---------- activity list ---------- */

    .list-card {
        background: var(--bt-card);
        border: 1px solid var(--bt-border);
        border-radius: 20px;
        box-shadow: var(--bt-shadow);
        overflow: hidden;
    }

    .list-day {
        padding: 10px 16px 6px;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: var(--bt-muted);
        background: var(--bt-soft);
    }

    .list-row {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 12px 16px;
        border-bottom: 1px solid var(--bt-border);
    }

    .list-row:last-child {
        border-bottom: none;
    }

    .list-main {
        flex: 1;
        min-width: 0;
    }

    .list-name {
        font-size: 15px;
        font-weight: 600;
        color: var(--bt-text);
    }

    .list-meta {
        font-size: 13px;
        color: var(--bt-muted);
    }

    .list-ago {
        font-size: 13px;
        color: var(--bt-muted);
        text-align: right;
        white-space: nowrap;
    }

    .empty {
        text-align: center;
        padding: 28px 16px;
        color: var(--bt-muted);
        font-size: 14px;
        background: var(--bt-card);
        border: 1px dashed var(--bt-border);
        border-radius: 20px;
    }

    .empty-icon {
        font-size: 30px;
        margin-bottom: 6px;
    }

    @media (max-width: 640px) {

        .block-container {
            padding-left: 16px;
            padding-right: 16px;
        }

        .app-title {
            font-size: 27px;
        }

        .hero {
            padding: 22px 12px 20px;
        }

    }

    </style>
    """,
    unsafe_allow_html=True
)


# ==========================================
# HTML HELPERS
# ==========================================
# Why the old version showed raw HTML tags:
# st.markdown() parses Markdown first. Blank lines
# and indented lines inside the HTML were treated as
# the end of an HTML block / an indented code block.
#
# Fix: collapse the markup onto a single line and
# render it with st.html(), which does not run it
# through the Markdown parser at all.

def compact(markup):

    return "".join(
        line.strip()
        for line in markup.strip().splitlines()
    )


def render(markup):

    st.html(compact(markup))


def section(title, aside=""):

    render(
        f"""
        <div class="section">
            <div class="section-title">{title}</div>
            <div class="section-aside">{aside}</div>
        </div>
        """
    )


def empty_state(icon, message):

    render(
        f"""
        <div class="empty">
            <div class="empty-icon">{icon}</div>
            <div>{message}</div>
        </div>
        """
    )


# ==========================================
# GOOGLE SHEETS DATA MANAGEMENT
# ==========================================

@st.cache_resource
def get_lock():
    return RLock()


@st.cache_resource(show_spinner=False)
def get_worksheet():
    settings = st.secrets["google_sheets"]
    creds = Credentials.from_service_account_info(
        dict(st.secrets["gcp_service_account"]),
        scopes=["https://www.googleapis.com/auth/spreadsheets"]
    )
    book = gspread.authorize(creds).open_by_key(settings["spreadsheet_id"])
    return book.worksheet(settings["worksheet_name"])


def load_data():
    try:
        with get_lock():
            values = get_worksheet().get("A:C")

        if not values or values[0] != COLUMNS:
            st.error("The first row must contain ID, Timestamp and Activity in A1:C1.")
            st.stop()

        rows = [row for row in values[1:] if any(row)]
        df = pd.DataFrame(rows, columns=COLUMNS)
        df["Timestamp"] = pd.to_datetime(
            df["Timestamp"], format="mixed", utc=True, errors="coerce"
        )
        if (df.isna().any().any() or df["ID"].eq("").any()
                or df["ID"].duplicated().any()
                or not df["Activity"].isin(ACTIVITY_ICONS).all()):
            st.error("Check the sheet for missing or duplicate IDs, invalid dates or unknown activities.")
            st.stop()

        return df.sort_values("Timestamp", ascending=False).reset_index(drop=True)

    except Exception as exc:
        st.error(f"Could not read Google Sheets ({type(exc).__name__}). Check access and reload.")
        st.stop()


def record_activity(activity):
    entry = [str(uuid.uuid4()), datetime.now(UTC).isoformat(), activity]
    try:
        with get_lock():
            get_worksheet().append_row(entry, value_input_option="RAW", table_range="A1:C")
        st.session_state["message"] = f"{ACTIVITY_ICONS[activity]} {LABELS[activity]} recorded!"
    except Exception:
        st.session_state["sheet_error"] = "Save unconfirmed. Check recent activity before tapping again."


def delete_activity(activity_id):
    try:
        with get_lock():
            sheet = get_worksheet()
            ids = sheet.col_values(1)
            if activity_id not in ids[1:]:
                st.session_state["message"] = "Entry already removed"
                return
            if ids.count(activity_id) != 1:
                st.session_state["sheet_error"] = "Duplicate ID. Check the sheet before undoing."
                return
            sheet.delete_rows(ids.index(activity_id) + 1)
        st.session_state["message"] = "Entry removed"
    except Exception:
        st.session_state["sheet_error"] = "Undo unconfirmed. Check recent activity before trying again."


# ==========================================
# TIME CALCULATIONS
# ==========================================

def time_ago(timestamp):

    now = datetime.now(UTC)

    difference = now - timestamp

    minutes = max(
        0,
        int(difference.total_seconds() // 60)
    )

    hours, minutes = divmod(minutes, 60)

    if hours == 0 and minutes == 0:
        return "Just now"

    if hours == 0:
        return f"{minutes} min ago"

    if minutes == 0:
        return f"{hours}h ago"

    return f"{hours}h {minutes}m ago"


def format_duration(minutes):

    minutes = round(minutes)

    hours, remaining = divmod(minutes, 60)

    if hours == 0:
        return f"{remaining} min"

    return f"{hours}h {remaining}m"


def get_last_activity(df, activity):

    filtered = df[df["Activity"] == activity]

    if filtered.empty:
        return None

    return filtered["Timestamp"].max()


def format_clock(timestamp):

    return timestamp.astimezone(
        TIMEZONE
    ).strftime("%I:%M %p").lstrip("0")


def day_label(date):

    today = datetime.now(TIMEZONE).date()

    if date == today:
        return "Today"

    if date == today - timedelta(days=1):
        return "Yesterday"

    return date.strftime("%A, %d %b")


# ==========================================
# ACTIVITY LIST (SHARED BY HOME + HISTORY)
# ==========================================

def activity_list_html(rows, show_ago=True):

    parts = []

    last_day = None

    for _, row in rows.iterrows():

        local_time = row["Timestamp"].astimezone(TIMEZONE)

        if local_time.date() != last_day:

            last_day = local_time.date()

            parts.append(
                f'<div class="list-day">{day_label(last_day)}</div>'
            )

        activity = row["Activity"]

        icon = ACTIVITY_ICONS[activity]

        ago = (
            f'<div class="list-ago">{time_ago(row["Timestamp"])}</div>'
            if show_ago
            else ""
        )

        parts.append(
            f'<div class="list-row">'
            f'<div class="icon-bubble tint-{activity.lower()}">{icon}</div>'
            f'<div class="list-main">'
            f'<div class="list-name">{LABELS[activity]}</div>'
            f'<div class="list-meta">{format_clock(local_time)}</div>'
            f'</div>'
            f'{ago}'
            f'</div>'
        )

    return f'<div class="list-card">{"".join(parts)}</div>'


# ==========================================
# CHART STYLING
# ==========================================

def style_figure(fig, height=300, **layout):

    layout = {
        "margin": dict(l=10, r=10, t=30, b=10),
        **layout
    }

    fig.update_layout(
        height=height,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        dragmode=False,
        font=dict(size=13),
        **layout
    )

    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        fixedrange=True
    )

    fig.update_yaxes(
        gridcolor="rgba(128,128,128,0.18)",
        zeroline=False,
        fixedrange=True
    )

    return fig


# ==========================================
# GENERATE DUMMY DATA
# ==========================================

def generate_dummy_data():

    rng = random.Random(42)

    records = []

    now = datetime.now(TIMEZONE)

    for day in range(7):

        date = now.date() - timedelta(days=day)

        midnight = datetime.combine(
            date,
            datetime.min.time(),
            tzinfo=TIMEZONE
        )

        # Generate 7-11 feeds per day.

        number_of_feeds = rng.randint(7, 11)

        for i in range(number_of_feeds):

            minutes = int(
                i * (1440 / number_of_feeds)
            ) + rng.randint(5, 45)

            timestamp = midnight + timedelta(
                minutes=minutes
            )

            if timestamp <= now:

                records.append({
                    "ID": str(uuid.uuid4()),
                    "Timestamp": timestamp.astimezone(UTC),
                    "Activity": rng.choice(METHODS)
                })

        # Generate 5-9 pee events per day.

        for _ in range(rng.randint(5, 9)):

            timestamp = midnight + timedelta(
                minutes=rng.randint(0, 1439)
            )

            if timestamp <= now:

                records.append({
                    "ID": str(uuid.uuid4()),
                    "Timestamp": timestamp.astimezone(UTC),
                    "Activity": "Pee"
                })

        # Generate 1-4 poo events per day.

        for _ in range(rng.randint(1, 4)):

            timestamp = midnight + timedelta(
                minutes=rng.randint(0, 1439)
            )

            if timestamp <= now:

                records.append({
                    "ID": str(uuid.uuid4()),
                    "Timestamp": timestamp.astimezone(UTC),
                    "Activity": "Poo"
                })

    df = pd.DataFrame(records, columns=COLUMNS)

    df["Timestamp"] = pd.to_datetime(
        df["Timestamp"],
        utc=True
    )

    return df.sort_values(
        "Timestamp",
        ascending=False
    )


# ==========================================
# HOME PAGE
# ==========================================

def show_home(df):

    today = datetime.now(TIMEZONE).date()

    today_data = df[
        df["Timestamp"].dt.tz_convert(TIMEZONE).dt.date
        == today
    ]

    feeding = df[df["Activity"].isin(FEEDS)]
    last_feed = None if feeding.empty else feeding.iloc[0]["Timestamp"]
    heading = "Last feeding"
    if not feeding.empty:
        kind = feeding.iloc[0]["Activity"]
        heading = f"{ACTIVITY_ICONS[kind]} Last feed · {LABELS[kind]}"

    if last_feed is not None:

        elapsed = time_ago(last_feed)

        feed_time = (
            f"{last_feed.astimezone(TIMEZONE).strftime('%d %b')}"
            f" · {format_clock(last_feed)}"
        )

    else:

        elapsed = "No feeds yet"

        feed_time = "Tap below to record a feed"

    # Last feeding card

    render(
        f"""
        <div class="hero">
            <div class="hero-pill">{heading}</div>
            <div class="hero-main">{elapsed}</div>
            <div class="hero-sub">{feed_time}</div>
        </div>
        """
    )

    # Main action buttons

    with st.container(horizontal=True, gap="small"):
        for kind in METHODS:
            st.button(f"{ACTIVITY_ICONS[kind]} {LABELS[kind]}",
                      key=f"btn_{kind.lower()}", type="primary", width="stretch",
                      on_click=record_activity, args=(kind,))

    with st.container(horizontal=True):

        st.button(
            "💧 Pee",
            key="btn_pee",
            width="stretch",
            on_click=record_activity,
            args=("Pee",)
        )

        st.button(
            "💩 Poo",
            key="btn_poo",
            width="stretch",
            on_click=record_activity,
            args=("Poo",)
        )

    # Undo last entry

    if not df.empty:

        last_entry = df.iloc[0]

        st.button(
            f"↩ Undo last {LABELS[last_entry['Activity']]}",
            key="btn_undo",
            type="tertiary",
            on_click=delete_activity,
            args=(last_entry["ID"],)
        )

    # Today's summary

    section(
        "Today",
        datetime.now(TIMEZONE).strftime("%a, %d %b")
    )

    counts = today_data["Activity"].value_counts()

    unknown = int(counts.get("Feed", 0))
    counts = counts.to_dict()
    counts["Feed"] = sum(counts.get(k, 0) for k in FEEDS)
    stat_cards = ""

    for activity, label in [
        ("Feed", "Feeds"),
        ("Pee", "Pee"),
        ("Poo", "Poo")
    ]:

        stat_cards += f"""
            <div class="stat">
                <div class="icon-bubble tint-{activity.lower()}">
                    {ACTIVITY_ICONS[activity]}
                </div>
                <div class="stat-value">{int(counts.get(activity, 0))}</div>
                <div class="stat-label">{label}</div>
            </div>
        """

    render(f'<div class="stats">{stat_cards}</div>')

    if unknown:
        st.caption(f"{unknown} of today's feeds have no recorded method.")

    last_cards = ""

    for activity, label in [("Bottle", "Bottle · " + str(counts.get("Bottle", 0)) + " today"), ("Breast", "Breast · " + str(counts.get("Breast", 0)) + " today"), ("Pee", "Last pee"), ("Poo", "Last poo")]:

        last_time = get_last_activity(df, activity)

        value = time_ago(last_time) if last_time is not None else "—"
        if activity in METHODS and last_time is not None:
            value = "Last " + value

        last_cards += f"""
            <div class="last-card">
                <div class="icon-bubble tint-{activity.lower()}">
                    {ACTIVITY_ICONS[activity]}
                </div>
                <div>
                    <div class="last-label">{label}</div>
                    <div class="last-value">{value}</div>
                </div>
            </div>
        """

    render(f'<div class="last-grid">{last_cards}</div>')

    # Recent activities

    section("Recent activity")

    if df.empty:

        empty_state("🌱", "No activities recorded yet.")

    else:

        render(activity_list_html(df.head(10)))


# ==========================================
# ANALYTICS PAGE
# ==========================================

def show_analytics(df):

    section("Baby insights", "Last 7 days")

    use_dummy = st.toggle(
        "Show sample data",
        value=df.empty
    )

    if use_dummy:

        df = generate_dummy_data()

        st.info(
            "Showing 7 days of sample data. "
            "Your actual records are unaffected."
        )

    if df.empty:

        empty_state("📊", "Record some activities to see insights.")

        return

    df = df.copy()

    df["LocalTime"] = (
        df["Timestamp"].dt.tz_convert(TIMEZONE)
    )

    df["Date"] = df["LocalTime"].dt.date

    df["Hour"] = df["LocalTime"].dt.hour

    today = datetime.now(TIMEZONE).date()

    start_date = today - timedelta(days=6)

    df = df[
        (df["Date"] >= start_date)
        & (df["Date"] <= today)
    ]

    if df.empty:

        empty_state("📅", "No activities recorded in the last 7 days.")

        return

    dates = [
        start_date + timedelta(days=i)
        for i in range(7)
    ]

    daily = (
        df.groupby(["Date", "Activity"])
        .size()
        .unstack(fill_value=0)
        .reindex(
            index=dates,
            columns=[*FEEDS, "Pee", "Poo"],
            fill_value=0
        )
        .reset_index()
    )

    daily["Day"] = pd.to_datetime(
        daily["Date"]
    ).dt.strftime("%a")

    # ======================================
    # CHART 1 - DAILY FEEDING FREQUENCY
    # ======================================

    daily["Unspecified"] = daily["Feed"]
    daily["Feed"] = daily[FEEDS].sum(axis=1)
    section("Feeding method", "Last 7 days")
    st.write(f"**{daily['Feed'].sum()} feeds** · {daily['Bottle'].sum()} bottle · "
             f"{daily['Breast'].sum()} breast")
    unknown = daily["Unspecified"].sum()
    if unknown:
        st.caption(f"{unknown} unspecified feeds count toward overall feeding statistics. "
                   "The bars show feeds with a recorded method.")
    fig_feed = px.bar(daily, x="Day", y=METHODS, barmode="group",
                      color_discrete_map=ACTIVITY_COLORS)
    for trace in fig_feed.data:
        trace.update(text=[str(n) if n else "" for n in trace.y],
                     textposition="outside", cliponaxis=False,
                     hovertemplate="%{x} · %{fullData.name}: %{y}<extra></extra>")
    peak = int(daily[METHODS].max().max())
    style_figure(fig_feed, height=315, xaxis_title=None, yaxis_title=None,
                 legend=dict(orientation="h", title_text="", y=1.04, yanchor="bottom"),
                 margin=dict(l=4,r=4,t=48,b=8), bargap=0.22, bargroupgap=0.08,
                 yaxis=dict(range=[0, peak+2], dtick=max(1, (peak+4)//5)))

    st.plotly_chart(
        fig_feed,
        width="stretch",
        config={"displayModeBar": False}
    )

    st.caption(
        "Today is still in progress. "
        "A missing bar means no feeds were logged for that method."
    )

    # ======================================
    # FEEDING STATISTICS
    # ======================================

    feeds = df[
        df["Activity"].isin(FEEDS)
    ].sort_values("Timestamp")

    completed_days = daily[
        daily["Date"] < today
    ]

    recorded_days = completed_days[
        completed_days["Feed"] > 0
    ]

    if not recorded_days.empty:

        average_feeds = recorded_days["Feed"].mean()

        st.metric(
            "Average feeds per recorded day",
            f"{average_feeds:.1f}",
            border=True
        )

        st.caption(
            "Excludes today and days without recorded feeds."
        )

    if len(feeds) >= 2:

        intervals = (
            feeds["Timestamp"]
            .diff()
            .dt.total_seconds()
            .dropna() / 60
        )

        average_interval = intervals.mean()

        longest_interval = intervals.max()

        shortest_interval = intervals.min()

        gap_columns = st.columns(3)

        gap_columns[0].metric(
            "⏱️ Average gap",
            format_duration(average_interval),
            border=True
        )

        gap_columns[1].metric(
            "🌙 Longest gap",
            format_duration(longest_interval),
            border=True
        )

        gap_columns[2].metric(
            "⚡ Shortest gap",
            format_duration(shortest_interval),
            border=True
        )

        st.caption(
            "Calculated from recorded feeds. "
            "Missed entries can affect these numbers."
        )

    # ======================================
    # CHART 2 - PEE AND POO
    # ======================================

    section("💧 Diaper activity", "Per day")

    fig_diaper = px.bar(
        daily,
        x="Day",
        y=["Pee", "Poo"],
        barmode="group",
        color_discrete_map={
            "Pee": ACTIVITY_COLORS["Pee"],
            "Poo": ACTIVITY_COLORS["Poo"]
        }
    )

    fig_diaper.update_traces(
        hovertemplate="%{x}: %{y}<extra>%{fullData.name}</extra>"
    )

    style_figure(
        fig_diaper,
        height=300,
        xaxis_title=None,
        yaxis_title=None,
        legend_title=None,
        legend=dict(
            orientation="h",
            y=1.15
        ),
        margin=dict(l=10, r=10, t=40, b=10),
        bargap=0.3
    )

    st.plotly_chart(
        fig_diaper,
        width="stretch",
        config={"displayModeBar": False}
    )

    # ======================================
    # CHART 3 - FEEDING PATTERNS
    # ======================================

    section("🕐 Feeding patterns", "Time of day")

    st.caption(
        "Which times of day have the most recorded feeds?"
    )

    if not feeds.empty:

        hourly = (
            feeds.groupby("Hour")
            .size()
            .reindex(range(24), fill_value=0)
            .reset_index(name="Feeds")
        )

        fig_hour = px.bar(
            hourly,
            x="Hour",
            y="Feeds",
            color_discrete_sequence=["#65C6A2"]
        )

        fig_hour.update_traces(
            hovertemplate="%{x}:00 — %{y} feeds<extra></extra>"
        )

        style_figure(
            fig_hour,
            height=280,
            xaxis_title=None,
            yaxis_title=None,
            xaxis=dict(
                tickmode="array",
                tickvals=[0, 4, 8, 12, 16, 20],
                ticktext=[
                    "12am",
                    "4am",
                    "8am",
                    "12pm",
                    "4pm",
                    "8pm"
                ]
            ),
            margin=dict(l=10, r=10, t=15, b=10)
        )

        st.plotly_chart(
            fig_hour,
            width="stretch",
            config={"displayModeBar": False}
        )

        day_feeds = len(
            feeds[
                (feeds["Hour"] >= 6)
                & (feeds["Hour"] < 18)
            ]
        )

        night_feeds = len(feeds) - day_feeds

        day_columns = st.columns(2)

        day_columns[0].metric(
            "☀️ Daytime feeds",
            day_feeds,
            help="6 AM – 6 PM",
            border=True
        )

        day_columns[1].metric(
            "🌙 Nighttime feeds",
            night_feeds,
            help="6 PM – 6 AM",
            border=True
        )

    # ======================================
    # WEEKLY SUMMARY TABLE
    # ======================================

    section("📅 Weekly summary")

    summary = daily[["Date", "Feed", *METHODS, "Unspecified", "Pee", "Poo"]].copy()

    summary["Date"] = pd.to_datetime(
        summary["Date"]
    ).dt.strftime("%a, %d %b")

    summary = summary.rename(columns={
        "Feed": "All feeds",
        "Pee": "💧 Pee",
        "Poo": "💩 Poo"
    })

    st.dataframe(
        summary,
        hide_index=True,
        width="stretch"
    )

    st.caption(
        "These insights describe logged activities only. "
        "They are not medical recommendations."
    )


# ==========================================
# HISTORY PAGE
# ==========================================

def show_history(df):

    section("Activity history")

    filter_columns = st.columns(2)

    selected_date = filter_columns[0].date_input(
        "Select a date",
        value=datetime.now(TIMEZONE).date(),
        max_value=datetime.now(TIMEZONE).date()
    )

    selected_activity = filter_columns[1].selectbox(
        "Activity type",
        ["All", "All feeds", *FEEDS, "Pee", "Poo"],
        format_func=lambda x: LABELS.get(x, x)
    )

    filtered = df[
        df["Timestamp"].dt.tz_convert(TIMEZONE).dt.date
        == selected_date
    ].copy()

    if selected_activity == "All feeds":
        filtered = filtered[filtered["Activity"].isin(FEEDS)]
    elif selected_activity != "All":

        filtered = filtered[
            filtered["Activity"] == selected_activity
        ]

    if filtered.empty:

        empty_state("🗓️", "No records found for this date.")

    else:

        render(activity_list_html(filtered, show_ago=False))

        st.caption(f"Total records — {len(filtered)}")

    section("💾 Download backup")

    st.download_button(
        label="Download all records as CSV",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name="baby_data.csv",
        mime="text/csv",
        width="stretch",
        disabled=df.empty
    )

    st.caption(
        "Download regularly when using Streamlit Community Cloud."
    )


# ==========================================
# MAIN APPLICATION
# ==========================================

render(
    """
    <div class="app-header">
        <div class="app-title">👶 Baby Tracker</div>
        <div class="app-subtitle">Little moments, lovingly recorded</div>
    </div>
    """
)


@st.fragment(run_every="30s")
def main():

    if "message" in st.session_state:

        st.toast(
            st.session_state.pop("message")
        )

    if "sheet_error" in st.session_state:
        st.error(st.session_state.pop("sheet_error"))

    df = load_data()

    home_tab, analytics_tab, history_tab = st.tabs([
        "🏠 Home",
        "📊 Insights",
        "📋 History"
    ])

    with home_tab:

        show_home(df)

    with analytics_tab:

        show_analytics(df)

    with history_tab:

        show_history(df)

    st.caption(
        f"Timezone — {TIMEZONE} · Updates every 30 seconds"
    )


main()