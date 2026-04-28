import streamlit as st


def apply_theme():
    st.markdown(
        """
        <style>
        :root {
            --advisor-bg: #111827;
            --advisor-panel: #172033;
            --advisor-panel-soft: #1f2a44;
            --advisor-border: #31415f;
            --advisor-text: #e6edf7;
            --advisor-text-muted: #a9b7cc;
            --advisor-accent: #60a5fa;
        }

        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stHeader"] {
            background: var(--advisor-bg);
            color: var(--advisor-text);
        }

        [data-testid="stHeader"] {
            border-bottom: 1px solid rgba(49, 65, 95, 0.7);
        }

        .block-container {
            max-width: 1280px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }

        [data-testid="stSidebar"] {
            background: #0b1220;
        }

        [data-testid="stSidebar"] * {
            color: var(--advisor-text);
        }

        [data-testid="stSidebar"] [data-testid="stAlert"] * {
            color: inherit;
        }

        h1, h2, h3,
        p, li, label,
        [data-testid="stMarkdownContainer"] {
            color: var(--advisor-text);
        }

        h1, h2, h3 {
            letter-spacing: 0;
        }

        div[data-testid="stMetric"],
        div[data-testid="stExpander"],
        div[data-testid="stForm"],
        div[data-testid="stDataFrame"],
        div[data-testid="stPlotlyChart"],
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background: var(--advisor-panel);
            border: 1px solid var(--advisor-border);
            border-radius: 8px;
        }

        div[data-testid="stMetric"] {
            padding: 1rem;
        }

        div[data-testid="stMetric"] label,
        div[data-testid="stMetric"] [data-testid="stMetricValue"],
        div[data-testid="stMetric"] [data-testid="stMetricDelta"] {
            color: var(--advisor-text);
        }

        div[data-testid="stChatMessage"] {
            background: var(--advisor-panel);
            border: 1px solid var(--advisor-border);
            border-radius: 8px;
            padding: 0.85rem 1rem;
            margin-bottom: 0.75rem;
        }

        div[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) {
            border-left: 4px solid var(--advisor-accent);
        }

        div[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
            border-left: 4px solid #10b981;
        }

        div[data-testid="stChatFloatingInputContainer"] {
            background: linear-gradient(180deg, rgba(17, 24, 39, 0), var(--advisor-bg) 30%);
            padding-bottom: 1rem;
        }

        textarea,
        input,
        div[data-baseweb="select"] > div,
        div[data-baseweb="input"] > div,
        div[data-baseweb="textarea"] > div {
            background: var(--advisor-panel-soft);
            border-color: var(--advisor-border);
            color: var(--advisor-text);
        }

        button[kind="primary"] {
            background: var(--advisor-accent);
            border-color: var(--advisor-accent);
            color: #07111f;
        }

        button[kind="secondary"] {
            background: var(--advisor-panel-soft);
            border-color: var(--advisor-border);
            color: var(--advisor-text);
        }

        .advisor-session-strip {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.75rem;
            margin: 1rem 0;
        }

        .advisor-session-strip > div {
            background: var(--advisor-panel);
            border: 1px solid var(--advisor-border);
            border-radius: 8px;
            padding: 0.75rem 0.9rem;
        }

        .advisor-kicker {
            color: var(--advisor-text-muted);
            font-size: 0.78rem;
            text-transform: uppercase;
            margin-bottom: 0.2rem;
        }

        .advisor-value {
            color: var(--advisor-text);
            font-weight: 700;
            overflow-wrap: anywhere;
        }

        @media (max-width: 760px) {
            .block-container {
                padding-left: 1rem;
                padding-right: 1rem;
            }

            .advisor-session-strip {
                display: block;
            }

            .advisor-session-strip > div {
                margin-bottom: 0.75rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
