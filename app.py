import streamlit as st
from crawlers import crawl_ppomppu, crawl_algumon, crawl_naver_cafe, crawl_naver_cafe_30786704

st.set_page_config(
    page_title="핫딜 레이더",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    /* ── 전역 폰트 & 배경 ── */
    html, body, [class*="css"], .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        background-color: #ffffff !important;
        color: #09090b !important;
    }

    /* ── 사이드바 ── */
    section[data-testid="stSidebar"] {
        background-color: #fafafa !important;
        border-right: 1px solid #e4e4e7 !important;
    }
    section[data-testid="stSidebar"] * {
        color: #09090b !important;
    }
    section[data-testid="stSidebar"] .stCheckbox label {
        font-size: 0.875rem;
        font-weight: 500;
        color: #3f3f46 !important;
    }

    /* ── 사이드바 버튼 ── */
    section[data-testid="stSidebar"] .stButton > button,
    section[data-testid="stSidebar"] .stButton > button p {
        background-color: #18181b !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 6px !important;
        font-weight: 500 !important;
        font-size: 0.875rem !important;
        padding: 0.5rem 1rem !important;
        width: 100% !important;
        height: 36px !important;
        letter-spacing: -0.01em;
        transition: background-color 0.15s;
    }
    section[data-testid="stSidebar"] .stButton > button:hover {
        background-color: #27272a !important;
    }

    /* ── 메인 헤더 ── */
    .page-title {
        font-size: 1.5rem;
        font-weight: 700;
        letter-spacing: -0.025em;
        color: #09090b;
        margin-bottom: 2px;
    }
    .page-desc {
        font-size: 0.875rem;
        color: #71717a;
        margin-bottom: 1.5rem;
    }

    /* ── 구분선 ── */
    hr {
        border: none;
        border-top: 1px solid #e4e4e7 !important;
        margin: 1rem 0 !important;
    }

    /* ── 메트릭 카드 ── */
    [data-testid="metric-container"] {
        background: #fafafa;
        border: 1px solid #e4e4e7;
        border-radius: 8px;
        padding: 1rem 1.25rem !important;
    }
    [data-testid="metric-container"] [data-testid="stMetricLabel"] {
        font-size: 0.8rem !important;
        font-weight: 500 !important;
        color: #71717a !important;
    }
    [data-testid="metric-container"] [data-testid="stMetricValue"] {
        font-size: 1.5rem !important;
        font-weight: 700 !important;
        color: #09090b !important;
    }

    /* ── 탭 ── */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0;
        border-bottom: 1px solid #e4e4e7;
        background: transparent;
    }
    .stTabs [data-baseweb="tab"] {
        font-size: 0.875rem !important;
        font-weight: 500 !important;
        color: #71717a !important;
        border-radius: 0 !important;
        padding: 0.6rem 1rem !important;
        border-bottom: 2px solid transparent !important;
        background: transparent !important;
    }
    .stTabs [aria-selected="true"] {
        color: #09090b !important;
        border-bottom: 2px solid #09090b !important;
        background: transparent !important;
    }
    .stTabs [data-baseweb="tab-highlight"] {
        display: none;
    }

    /* ── 새로고침 버튼 ── */
    .stButton > button[kind="secondary"] {
        background: transparent !important;
        border: 1px solid #e4e4e7 !important;
        border-radius: 6px !important;
        color: #3f3f46 !important;
        font-size: 0.8rem !important;
        font-weight: 500 !important;
        padding: 0.3rem 0.75rem !important;
        height: 32px !important;
    }
    .stButton > button[kind="secondary"]:hover {
        background: #f4f4f5 !important;
        border-color: #d4d4d8 !important;
    }

    /* ── 상태 배지 ── */
    .badge {
        display: inline-flex;
        align-items: center;
        padding: 2px 8px;
        border-radius: 9999px;
        font-size: 0.72rem;
        font-weight: 500;
        line-height: 1.6;
    }
    .badge-success {
        background: #f0fdf4;
        color: #16a34a;
        border: 1px solid #bbf7d0;
    }
    .badge-empty {
        background: #fefce8;
        color: #ca8a04;
        border: 1px solid #fef08a;
    }
    .badge-pending {
        background: #f4f4f5;
        color: #71717a;
        border: 1px solid #e4e4e7;
    }

    /* ── 데이터프레임 ── */
    [data-testid="stDataFrame"] {
        border: 1px solid #e4e4e7 !important;
        border-radius: 8px !important;
        overflow: hidden;
    }
    [data-testid="stDataFrame"] th {
        background: #fafafa !important;
        font-size: 0.8rem !important;
        font-weight: 600 !important;
        color: #3f3f46 !important;
        border-bottom: 1px solid #e4e4e7 !important;
    }
    [data-testid="stDataFrame"] td {
        font-size: 0.85rem !important;
        color: #09090b !important;
    }

    /* ── 알림 박스 ── */
    [data-testid="stAlert"] {
        border-radius: 8px !important;
        font-size: 0.875rem !important;
    }

    /* ── 프로그레스 바 ── */
    [data-testid="stProgress"] > div > div {
        background-color: #09090b !important;
        border-radius: 9999px !important;
    }
    [data-testid="stProgress"] > div {
        border-radius: 9999px !important;
        background: #e4e4e7 !important;
    }

    /* ── 캡션 ── */
    .stCaption, [data-testid="stCaptionContainer"] {
        color: #71717a !important;
        font-size: 0.8rem !important;
    }

    /* ── 전체 여백 ── */
    .block-container {
        padding-top: 3.5rem !important;
        padding-bottom: 2rem !important;
    }
</style>
""", unsafe_allow_html=True)

TABS_CONFIG = [
    {"name": "뽐뿌",        "key": "ppomppu",      "fn": crawl_ppomppu,             "icon": "🛒"},
    {"name": "알구몬",       "key": "algumon",      "fn": crawl_algumon,             "icon": "🏷️"},
    {"name": "네이버 카페 1", "key": "naver_cafe_1", "fn": crawl_naver_cafe,          "icon": "☕"},
    {"name": "네이버 카페 2", "key": "naver_cafe_2", "fn": crawl_naver_cafe_30786704, "icon": "📌"},
]

if "data" not in st.session_state:
    st.session_state.data = {t["key"]: None for t in TABS_CONFIG}
if "last_updated" not in st.session_state:
    st.session_state.last_updated = None

# ── 사이드바 ─────────────────────────────────────────
with st.sidebar:
    st.markdown("#### 핫딜 레이더")
    st.markdown('<p style="font-size:0.8rem;color:#71717a;margin-top:-8px;">실시간 핫딜 통합 수집기</p>', unsafe_allow_html=True)
    st.markdown("---")

    st.markdown('<p style="font-size:0.75rem;font-weight:600;color:#71717a;text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px;">데이터 소스</p>', unsafe_allow_html=True)
    selected_sources = {}
    for tab in TABS_CONFIG:
        selected_sources[tab["key"]] = st.checkbox(
            f"{tab['icon']} {tab['name']}",
            value=True,
            key=f"chk_{tab['key']}",
        )

    st.markdown("---")
    fetch_all = st.button("수집 시작", width="stretch")

    st.markdown("---")
    st.markdown('<p style="font-size:0.75rem;font-weight:600;color:#71717a;text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px;">수집 현황</p>', unsafe_allow_html=True)
    for tab in TABS_CONFIG:
        df = st.session_state.data[tab["key"]]
        if df is None:
            badge = '<span class="badge badge-pending">대기중</span>'
        elif df.empty:
            badge = '<span class="badge badge-empty">없음</span>'
        else:
            badge = f'<span class="badge badge-success">{len(df)}건</span>'
        st.markdown(
            f'<div style="display:flex;justify-content:space-between;align-items:center;padding:4px 0;font-size:0.85rem;">'
            f'<span>{tab["icon"]} {tab["name"]}</span>{badge}</div>',
            unsafe_allow_html=True,
        )

    if st.session_state.last_updated:
        st.markdown("---")
        st.caption(f"업데이트: {st.session_state.last_updated}")

# ── 메인 ─────────────────────────────────────────────
st.markdown('<p class="page-title">🔥 핫딜 레이더</p>', unsafe_allow_html=True)
st.markdown('<p class="page-desc">실시간 핫딜 정보를 한눈에 모아보세요</p>', unsafe_allow_html=True)

cols = st.columns(len(TABS_CONFIG))
for col, tab in zip(cols, TABS_CONFIG):
    df = st.session_state.data[tab["key"]]
    count = len(df) if df is not None and not df.empty else 0
    with col:
        st.metric(label=f"{tab['icon']} {tab['name']}", value=f"{count}건")

st.markdown("---")

# 수집 실행
if fetch_all:
    targets = [t for t in TABS_CONFIG if selected_sources[t["key"]]]
    progress = st.progress(0, text="준비 중...")
    for i, tab in enumerate(targets):
        progress.progress(i / len(targets), text=f"{tab['icon']} {tab['name']} 수집 중...")
        st.session_state.data[tab["key"]] = tab["fn"]()
    progress.progress(1.0, text="완료!")
    progress.empty()

    from datetime import datetime
    st.session_state.last_updated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    st.rerun()

# 탭
tab_labels = [f"{t['icon']} {t['name']}" for t in TABS_CONFIG]
tabs = st.tabs(tab_labels)

for tab_ui, tab_cfg in zip(tabs, TABS_CONFIG):
    with tab_ui:
        df = st.session_state.data[tab_cfg["key"]]

        if df is None:
            st.info("사이드바에서 **수집 시작** 버튼을 눌러주세요.", icon="ℹ️")
        elif df.empty:
            st.warning("수집된 데이터가 없습니다. 다시 시도해 주세요.", icon="⚠️")
        else:
            col_left, col_right = st.columns([6, 1])
            with col_left:
                st.caption(f"총 {len(df)}건")
            with col_right:
                if st.button("새로고침", key=f"refresh_{tab_cfg['key']}", type="secondary"):
                    tab_cfg["fn"].clear()
                    st.session_state.data[tab_cfg["key"]] = tab_cfg["fn"]()
                    st.rerun()

            link_cols = [c for c in df.columns if "링크" in c]
            col_cfg = {c: st.column_config.LinkColumn(c, display_text="바로가기 →") for c in link_cols}

            st.dataframe(
                df,
                width="stretch",
                hide_index=True,
                column_config=col_cfg,
            )
