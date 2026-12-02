
import sys
from pathlib import Path

import streamlit as st
import pandas as pd

# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db_manager import (
    initialize_database,
    get_all_leads,
    get_recent_activity
)

st.set_page_config(
    page_title="LeadPilot AI | Dashboard",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --------------------------------------------------
# CUSTOM DESIGN SYSTEM
# --------------------------------------------------

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background: #f5f7fb;
    }

    [data-testid="stSidebar"] {
        background: #101a2c;
    }

    [data-testid="stSidebar"] * {
        color: #e5eaf3;
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] label {
        padding: 10px 12px;
        border-radius: 8px;
    }

    .brand {
        font-size: 25px;
        font-weight: 800;
        color: white;
        letter-spacing: -1px;
        padding: 12px 0 4px 0;
    }

    .brand-subtitle {
        color: #94a3b8;
        font-size: 12px;
        margin-bottom: 28px;
    }

    .page-heading {
        font-size: 30px;
        font-weight: 800;
        color: #172033;
        letter-spacing: -1px;
        margin-bottom: 3px;
    }

    .page-description {
        color: #64748b;
        font-size: 14px;
        margin-bottom: 25px;
    }

    .metric-card {
        background: white;
        border: 1px solid #e8edf4;
        border-radius: 14px;
        padding: 20px;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
    }

    .metric-label {
        color: #64748b;
        font-size: 13px;
        font-weight: 600;
    }

    .metric-value {
        color: #172033;
        font-size: 29px;
        font-weight: 800;
        margin-top: 9px;
    }

    .metric-note {
        color: #94a3b8;
        font-size: 12px;
        margin-top: 5px;
    }

    .section-heading {
        color: #172033;
        font-size: 18px;
        font-weight: 700;
        margin: 24px 0 12px 0;
    }

    div[data-testid="stDataFrame"] {
        border: 1px solid #e8edf4;
        border-radius: 12px;
        overflow: hidden;
    }

    .footer {
        color: #94a3b8;
        font-size: 12px;
        text-align: center;
        padding: 25px 0 10px 0;
    }

    div.stButton > button {
        border-radius: 9px;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# DATABASE
# --------------------------------------------------

@st.cache_data(ttl=5)
def load_leads():

    initialize_database()

    records = get_all_leads()

    columns = [
        "id", "name", "company", "role",
        "budget", "timeline", "message",
        "score", "category", "reasoning",
        "next_action", "created_at"
    ]

    df = pd.DataFrame(records, columns=columns)

    if not df.empty:
        df["score"] = pd.to_numeric(
            df["score"], errors="coerce"
        ).fillna(0)

    return df


# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

with st.sidebar:

    st.markdown(
        '<div class="brand">🎯 LeadPilot AI</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="brand-subtitle">INTELLIGENT SALES WORKSPACE</div>',
        unsafe_allow_html=True
    )

    st.divider()

    selected_page = st.radio(
        "WORKSPACE",
        [
            "Overview",
            "Leads",
            "AI Assistant",
            "Analytics",
            "Activity",
            "Settings"
        ],
        label_visibility="visible"
    )

    st.divider()

    st.caption("POWERED BY")
    st.markdown("Groq · MCP · SQLite")

    st.divider()

    st.caption("LeadPilot AI")
    st.caption("Portfolio Edition")


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

df = load_leads()

total_leads = len(df)

hot_leads = (
    int((df["category"] == "HOT").sum())
    if not df.empty else 0
)

warm_leads = (
    int((df["category"] == "WARM").sum())
    if not df.empty else 0
)

cold_leads = (
    int((df["category"] == "COLD").sum())
    if not df.empty else 0
)

average_score = (
    round(df["score"].mean(), 1)
    if not df.empty else 0
)


# --------------------------------------------------
# PAGE HEADER
# --------------------------------------------------

col_header, col_refresh = st.columns([5, 1])

with col_header:

    st.markdown(
        f'<div class="page-heading">{selected_page}</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="page-description">'
        'Manage prospects, monitor lead intelligence and grow your pipeline.'
        '</div>',
        unsafe_allow_html=True
    )

with col_refresh:

    st.write("")

    if st.button("↻ Refresh", use_container_width=True):
        st.cache_data.clear()
        st.rerun()


# --------------------------------------------------
# OVERVIEW
# --------------------------------------------------

if selected_page == "Overview":

    st.markdown(
        '<div class="section-heading">Business Overview</div>',
        unsafe_allow_html=True
    )

    metric_columns = st.columns(4)

    metrics = [
        ("Total Leads", total_leads, "All saved prospects"),
        ("Hot Leads", hot_leads, "High-priority prospects"),
        ("Average Score", f"{average_score}/100", "AI lead assessment"),
        ("Warm + Cold", warm_leads + cold_leads, "Other prospects")
    ]

    for column, metric in zip(metric_columns, metrics):

        with column:

            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-label">{metric[0]}</div>
                    <div class="metric-value">{metric[1]}</div>
                    <div class="metric-note">{metric[2]}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.markdown(
        '<div class="section-heading">Lead Distribution</div>',
        unsafe_allow_html=True
    )

    if df.empty:

        st.info(
            "Your pipeline is empty. Analyze your first prospect "
            "using the AI Assistant."
        )

    else:

        chart_col, category_col = st.columns(2)

        with chart_col:

            st.markdown("**Lead Scores**")

            score_chart = df[["name", "score"]].set_index("name")

            st.bar_chart(
                score_chart,
                color="#3563eb"
            )

        with category_col:

            st.markdown("**Lead Categories**")

            category_data = pd.DataFrame({
                "Category": ["HOT", "WARM", "COLD"],
                "Leads": [hot_leads, warm_leads, cold_leads]
            })

            st.bar_chart(
                category_data,
                x="Category",
                y="Leads",
                color="#16a36a"
            )

    st.markdown(
        '<div class="section-heading">Recent Leads</div>',
        unsafe_allow_html=True
    )

    if not df.empty:

        st.dataframe(
            df[
                [
                    "id", "name", "company",
                    "role", "score", "category"
                ]
            ].head(5),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No saved leads yet.")


# --------------------------------------------------
# LEADS
# --------------------------------------------------

elif selected_page == "Leads":

    st.markdown(
        '<div class="section-heading">Lead Management</div>',
        unsafe_allow_html=True
    )

    if df.empty:

        st.info("No saved leads available.")

    else:

        search = st.text_input(
            "Search leads",
            placeholder="Search by name, company or role..."
        )

        category_filter = st.selectbox(
            "Lead Category",
            ["ALL", "HOT", "WARM", "COLD"]
        )

        filtered = df.copy()

        if search:

            mask = (
                filtered["name"].str.contains(
                    search, case=False, na=False
                )
                |
                filtered["company"].str.contains(
                    search, case=False, na=False
                )
                |
                filtered["role"].str.contains(
                    search, case=False, na=False
                )
            )

            filtered = filtered[mask]

        if category_filter != "ALL":

            filtered = filtered[
                filtered["category"] == category_filter
            ]

        st.caption(f"{len(filtered)} leads found")

        st.dataframe(
            filtered[
                [
                    "id", "name", "company",
                    "role", "budget", "timeline",
                    "score", "category", "created_at"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

        st.markdown("### Lead Details")

        selected_id = (
            st.selectbox(
                "Select Lead ID",
                filtered["id"].tolist()
            )
            if not filtered.empty else None
        )

        if selected_id is not None:

            lead = filtered[
                filtered["id"] == selected_id
            ].iloc[0]

            st.subheader(lead["name"])

            left, right = st.columns(2)

            with left:

                st.write("**Company:**", lead["company"])
                st.write("**Role:**", lead["role"])
                st.write("**Budget:**", lead["budget"])
                st.write("**Timeline:**", lead["timeline"])

            with right:

                st.metric(
                    "AI Lead Score",
                    f"{int(lead['score'])}/100"
                )

                st.write("**Category:**", lead["category"])
                st.write("**Created:**", lead["created_at"])

            with st.expander("Lead Message"):
                st.write(lead["message"] or "Not provided.")

            with st.expander("AI Reasoning"):
                st.write(lead["reasoning"] or "Not available.")

            with st.expander("Recommended Next Action"):
                st.write(lead["next_action"] or "Not available.")


# --------------------------------------------------
# AI ASSISTANT
# --------------------------------------------------

elif selected_page == "AI Assistant":

    import runpy

    CHAT_FILE = Path(__file__).resolve().parent / "chat.py"

    runpy.run_path(
        str(CHAT_FILE),
        run_name="__main__"
    )


# --------------------------------------------------
# ANALYTICS
# --------------------------------------------------

elif selected_page == "Analytics":

    st.markdown(
        '<div class="section-heading">Pipeline Analytics</div>',
        unsafe_allow_html=True
    )

    if df.empty:

        st.info("No lead data available for analytics yet.")

    else:

        # PREPARE ANALYTICS DATA

        analytics_df = df.copy()

        analytics_df["created_at"] = pd.to_datetime(
            analytics_df["created_at"],
            errors="coerce"
        )

        analytics_df["budget_numeric"] = pd.to_numeric(
            analytics_df["budget"]
            .astype(str)
            .str.replace(r"[^\d.]", "", regex=True),
            errors="coerce"
        )

        # KEY PERFORMANCE METRICS

        total = len(analytics_df)
        average = analytics_df["score"].mean()

        hot_percentage = (
            (analytics_df["category"] == "HOT").sum() / total
        ) * 100

        average_budget = analytics_df["budget_numeric"].mean()

        metric_cols = st.columns(4)

        analytics_metrics = [
            ("Total Leads", total),
            ("Average Score", f"{average:.1f}/100"),
            ("HOT Lead Rate", f"{hot_percentage:.1f}%"),
            (
                "Average Budget",
                f"${average_budget:,.0f}"
                if pd.notna(average_budget)
                else "N/A"
            )
        ]

        for column, metric in zip(metric_cols, analytics_metrics):

            with column:

                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-label">{metric[0]}</div>
                        <div class="metric-value">{metric[1]}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

        # CATEGORY DISTRIBUTION

        st.markdown(
            '<div class="section-heading">Lead Distribution</div>',
            unsafe_allow_html=True
        )

        chart_left, chart_right = st.columns(2)

        with chart_left:

            st.markdown("**Lead Categories**")

            category_data = pd.DataFrame({
                "Category": ["HOT", "WARM", "COLD"],
                "Leads": [hot_leads, warm_leads, cold_leads]
            })

            st.bar_chart(
                category_data,
                x="Category",
                y="Leads",
                color="#3563eb"
            )

        with chart_right:

            st.markdown("**Lead Score Comparison**")

            score_data = analytics_df[
                ["name", "score"]
            ].set_index("name")

            st.bar_chart(
                score_data,
                color="#16a36a"
            )

        # LEAD CREATION TREND

        st.markdown(
            '<div class="section-heading">Lead Creation Trend</div>',
            unsafe_allow_html=True
        )

        dated_leads = analytics_df.dropna(
            subset=["created_at"]
        ).copy()

        if not dated_leads.empty:

            dated_leads["Date"] = (
                dated_leads["created_at"].dt.strftime("%Y-%m-%d")
            )

            daily_leads = (
                dated_leads.groupby("Date")
                .size()
                .rename("New Leads")
            )

            st.line_chart(
                daily_leads,
                color="#3563eb"
            )

        else:

            st.info("No valid lead creation dates available.")

        # BUDGET INSIGHTS

        st.markdown(
            '<div class="section-heading">Budget Insights</div>',
            unsafe_allow_html=True
        )

        budget_data = analytics_df.dropna(
            subset=["budget_numeric"]
        )

        if not budget_data.empty:

            budget_chart = budget_data[
                ["name", "budget_numeric"]
            ].set_index("name")

            budget_chart.columns = ["Budget (USD)"]

            st.bar_chart(
                budget_chart,
                color="#0d9488"
            )

        else:

            st.info("No numeric budget information available.")

        # TOP PERFORMING LEADS

        st.markdown(
            '<div class="section-heading">Top Performing Leads</div>',
            unsafe_allow_html=True
        )

        top_leads = analytics_df.sort_values(
            by="score",
            ascending=False
        )

        st.dataframe(
            top_leads[
                [
                    "id",
                    "name",
                    "company",
                    "score",
                    "category",
                    "budget"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )


# --------------------------------------------------
# ACTIVITY
# --------------------------------------------------
elif selected_page == "Activity":

    st.markdown(
        '<div class="section-heading">Recent Activity</div>',
        unsafe_allow_html=True
    )

    st.caption(
        "A history of lead creation, updates, and deletions."
    )

    activity_records = get_recent_activity(limit=100)

    if activity_records:

        for event in activity_records:

            event_id, action, lead_id, lead_name, details, created_at = event

            if action == "created":
                icon = "🟢"
                event_title = "Lead Created"

            elif action == "updated":
                icon = "🔵"
                event_title = "Lead Updated"

            elif action == "deleted":
                icon = "🔴"
                event_title = "Lead Deleted"

            else:
                icon = "⚪"
                event_title = action.title()

            with st.container(border=True):

                col1, col2 = st.columns([3, 1])

                with col1:
                    st.markdown(
                        f"**{icon} {event_title}**"
                    )

                    st.markdown(
                        f"**{lead_name}** · Lead ID: `{lead_id}`"
                    )

                    st.caption(details or "No additional details.")

                with col2:
                    st.caption(str(created_at))

    else:
        st.info(
            "No activity recorded yet. "
            "New lead operations will appear here."
        )

# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

elif selected_page == "Settings":

    st.markdown(
        '<div class="section-heading">Workspace Settings</div>',
        unsafe_allow_html=True
    )

    st.caption(
        "View your LeadPilot AI configuration and system status."
    )

    # APPLICATION INFORMATION

    st.markdown("### Application Information")

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Application", "LeadPilot AI")
        st.metric("Edition", "Portfolio Edition")

    with col2:
        st.metric("AI Provider", "Groq")
        st.metric("Agent Protocol", "MCP")

    st.divider()

    # AI CONFIGURATION

    st.markdown("### AI Configuration")

    st.write("**Provider:** Groq")

    st.write("**Model:** openai/gpt-oss-120b")

    st.caption(
        "The API key is stored in your local environment configuration "
        "and is intentionally not displayed."
    )

    st.divider()

    # DATABASE INFORMATION

    st.markdown("### Database")

    from database.db_manager import DB_PATH
    import sqlite3

    st.write(f"**Database file:** `{DB_PATH}`")

    try:
        connection = sqlite3.connect(DB_PATH)

        connection.execute("SELECT 1")

        connection.close()

        st.success("SQLite database connection is working.")

    except sqlite3.Error as error:

        st.error(f"Database connection failed: {error}")

    st.divider()

    # SYSTEM COMPONENTS

    st.markdown("### System Components")

    components = {
        "Streamlit Frontend": "Active",
        "Groq AI Integration": "Configured",
        "MCP Server": "Configured",
        "SQLite Database": "Configured",
        "Activity Logging": "Active"
    }

    for component, status in components.items():

        col1, col2 = st.columns([3, 1])

        with col1:
            st.write(component)

        with col2:
            st.success(status)

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown(
    '<div class="footer">'
    'LeadPilot AI · Intelligent Lead Management'
    '</div>',
    unsafe_allow_html=True
)
