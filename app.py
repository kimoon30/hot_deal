from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components
from crawlers import crawl_ppomppu, crawl_algumon, crawl_naver_cafe, crawl_naver_cafe_30786704
from crawlers import extract_detail_info, refine_text_for_sns
from card_generator import generate_card_news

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
if "cn_pending_url" not in st.session_state:
    st.session_state.cn_pending_url = None   # 핫딜 탭 → 카드뉴스 탭 연계용
if "cn_auto_extract" not in st.session_state:
    st.session_state.cn_auto_extract = False  # 자동 추출 트리거 플래그
if "cn_text" not in st.session_state:
    st.session_state.cn_text = {"main_copy": "", "sub_copy": "", "price": ""}
if "cn_image_url" not in st.session_state:
    st.session_state.cn_image_url = ""
if "cn_card_bytes" not in st.session_state:
    st.session_state.cn_card_bytes = None
if "active_tab" not in st.session_state:
    st.session_state.active_tab = 0
if "cn_show_result" not in st.session_state:
    st.session_state.cn_show_result = False
if "cn_raw_title" not in st.session_state:
    st.session_state.cn_raw_title = ""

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

    st.session_state.last_updated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    st.rerun()

# 탭
tab_labels = [f"{t['icon']} {t['name']}" for t in TABS_CONFIG] + ["✨ 카드뉴스"]
tabs = st.tabs(tab_labels)

# 카드뉴스 탭으로 자동 이동 (components.html로 JS 실행)
if st.session_state.active_tab == len(TABS_CONFIG):
    st.session_state.active_tab = 0
    components.html("""
    <script>
    (function() {
        // 부모 프레임의 탭 버튼 중 '카드뉴스' 텍스트 포함된 것을 클릭
        const tabs = window.parent.document.querySelectorAll('[data-baseweb="tab"]');
        for (const tab of tabs) {
            if (tab.innerText.includes('카드뉴스')) {
                tab.click();
                break;
            }
        }
    })();
    </script>
    """, height=0)

for tab_ui, tab_cfg in zip(tabs[:-1], TABS_CONFIG):
    with tab_ui:
        df = st.session_state.data[tab_cfg["key"]]

        if df is None:
            st.info("사이드바에서 **수집 시작** 버튼을 눌러주세요.", icon="ℹ️")
        elif df.empty:
            st.warning("수집된 데이터가 없습니다. 다시 시도해 주세요.", icon="⚠️")
        else:
            col_left, col_right = st.columns([6, 1])
            with col_left:
                st.caption(f"총 {len(df)}건 · 행을 선택하면 카드뉴스로 보낼 수 있습니다.")
            with col_right:
                if st.button("새로고침", key=f"refresh_{tab_cfg['key']}", type="secondary"):
                    tab_cfg["fn"].clear()
                    st.session_state.data[tab_cfg["key"]] = tab_cfg["fn"]()
                    st.rerun()

            link_cols = [c for c in df.columns if "링크" in c]
            col_cfg = {c: st.column_config.LinkColumn(c, display_text="바로가기 →") for c in link_cols}

            selection = st.dataframe(
                df,
                width="stretch",
                hide_index=True,
                column_config=col_cfg,
                on_select="rerun",
                selection_mode="single-row",
                key=f"df_{tab_cfg['key']}",
            )

            # 행 선택 시 하단에 액션 바 표시
            selected_rows = selection.selection.rows
            if selected_rows:
                row_idx = selected_rows[0]
                row = df.iloc[row_idx]
                selected_link = row.get("링크") if "링크" in df.columns else None
                selected_title = row.get("제목", "")

                st.markdown("---")
                ac_left, ac_right = st.columns([5, 1])
                with ac_left:
                    st.markdown(
                        f'<p style="font-size:0.85rem;color:#3f3f46;margin:0;">'
                        f'<b>선택됨:</b> {selected_title[:40]}{"…" if len(selected_title) > 40 else ""}</p>',
                        unsafe_allow_html=True,
                    )
                with ac_right:
                    if st.button("카드뉴스 만들기 →", key=f"to_card_{tab_cfg['key']}", type="primary"):
                        if selected_link:
                            st.session_state.cn_pending_url = selected_link
                            st.session_state.cn_raw_title = selected_title  # 제목 전달
                            st.session_state.cn_auto_extract = True
                            st.session_state.cn_text = {"main_copy": "", "sub_copy": "", "price": ""}
                            st.session_state.cn_card_bytes = None
                            st.session_state.cn_show_result = False
                            st.session_state.active_tab = len(TABS_CONFIG)
                            st.rerun()

# ── 결과 카드 CSS ─────────────────────────────────────────
st.markdown("""
<style>
.result-card {
    background: #fafafa;
    border: 1px solid #e4e4e7;
    border-radius: 12px;
    padding: 1.25rem;
    margin-top: 0.5rem;
}
.result-label {
    font-size: 0.72rem;
    font-weight: 600;
    color: #71717a;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 2px;
}
.result-value {
    font-size: 1rem;
    font-weight: 600;
    color: #09090b;
    margin-bottom: 0.75rem;
}
.result-price {
    font-size: 1.25rem;
    font-weight: 700;
    color: #e11d48;
    margin: 0;
}
</style>
""", unsafe_allow_html=True)

# ── 카드뉴스 탭 ───────────────────────────────────────────
with tabs[-1]:
    # ── 결과 화면 ──────────────────────────────────────────
    if st.session_state.cn_show_result and st.session_state.cn_card_bytes:
        st.markdown('<p style="font-size:1rem;font-weight:600;margin-bottom:1rem;">생성 완료</p>', unsafe_allow_html=True)

        res_img, res_info = st.columns([1, 1], gap="large")
        with res_img:
            st.image(st.session_state.cn_card_bytes, use_container_width=True)
            st.download_button(
                label="이미지 다운로드",
                data=st.session_state.cn_card_bytes,
                file_name="card_news.png",
                mime="image/png",
                use_container_width=True,
            )
        with res_info:
            t = st.session_state.cn_text
            st.markdown(f"""
            <div class="result-card">
                <p class="result-label">메인 카피</p>
                <p class="result-value">{t.get("main_copy","")}</p>
                <p class="result-label">서브 카피</p>
                <p class="result-value">{t.get("sub_copy","")}</p>
                <p class="result-label">가격</p>
                <p class="result-price">{t.get("price","—")}</p>
            </div>
            """, unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("다시 만들기", type="secondary", use_container_width=True):
                st.session_state.cn_show_result = False
                st.session_state.cn_card_bytes = None
                st.rerun()

    # ── 편집 화면 ──────────────────────────────────────────
    else:
        st.markdown('<p style="font-size:1rem;font-weight:600;margin-bottom:4px;">카드뉴스 자동 생성</p>', unsafe_allow_html=True)
        st.markdown('<p style="font-size:0.825rem;color:#71717a;margin-bottom:1.25rem;">핫딜 탭에서 게시글을 선택하거나, URL을 직접 입력하세요.</p>', unsafe_allow_html=True)

        col_input, col_preview = st.columns([1, 1], gap="large")

        with col_input:
            pending_url = st.session_state.cn_pending_url or ""
            if pending_url and st.session_state.get("cn_url_input", "") != pending_url:
                st.session_state["cn_url_input"] = pending_url
            url_input = st.text_input(
                "핫딜 URL",
                placeholder="https://www.ppomppu.co.kr/...",
                label_visibility="collapsed",
                key="cn_url_input",
            )

            extract_btn = st.button("정보 추출", type="secondary", key="extract_btn")

            auto_extract = st.session_state.cn_auto_extract
            if auto_extract:
                st.session_state.cn_auto_extract = False

            if (extract_btn and url_input) or (auto_extract and pending_url):
                target_url = url_input if url_input else pending_url
                st.session_state.cn_pending_url = None

                _extract_ok = False
                with st.status("정보 수집 중...", expanded=True) as status:
                    st.write("상품 페이지 접속 중...")
                    detail = extract_detail_info(target_url)
                    st.write("Gemini로 카피 생성 중...")
                    try:
                        raw_title = st.session_state.cn_raw_title or target_url
                        text = refine_text_for_sns(raw_title, detail.get("price", ""))
                    except RuntimeError as e:
                        status.update(label="한도 초과", state="error")
                        st.warning(str(e), icon="⏳")
                        text = None

                    if text:
                        st.session_state.cn_image_url = detail.get("image_url", "") or ""
                        _new_text = {
                            "main_copy": text.get("main_copy", ""),
                            "sub_copy":  text.get("sub_copy", ""),
                            "price":     detail.get("price", "") or "",
                        }
                        st.session_state.cn_text = _new_text
                        # widget key 직접 업데이트 (st.text_input key가 있으면 value= 파라미터가 무시됨)
                        st.session_state["main_copy_input"] = _new_text["main_copy"]
                        st.session_state["sub_copy_input"]  = _new_text["sub_copy"]
                        st.session_state["price_input"]     = _new_text["price"]
                        st.session_state.cn_card_bytes = None
                        status.update(label="완료", state="complete", expanded=False)
                        _extract_ok = True

                if _extract_ok:
                    st.rerun()

            st.markdown('<p style="font-size:0.8rem;font-weight:600;color:#3f3f46;margin-top:1rem;margin-bottom:6px;">텍스트 편집</p>', unsafe_allow_html=True)
            # key가 없을 때만 cn_text로 초기화 (추출 후 set한 값은 그대로 유지)
            if "main_copy_input" not in st.session_state:
                st.session_state["main_copy_input"] = st.session_state.cn_text["main_copy"]
            if "sub_copy_input" not in st.session_state:
                st.session_state["sub_copy_input"] = st.session_state.cn_text["sub_copy"]
            if "price_input" not in st.session_state:
                st.session_state["price_input"] = st.session_state.cn_text["price"]
            main_copy = st.text_input("메인 카피", key="main_copy_input")
            sub_copy  = st.text_input("서브 카피", key="sub_copy_input")
            price     = st.text_input("가격",      key="price_input")

            st.session_state.active_tab = 0

            generate_btn = st.button("카드뉴스 생성", type="primary", key="generate_btn", use_container_width=True)

            if generate_btn:
                text_data = {"main_copy": main_copy, "sub_copy": sub_copy, "price": price}
                st.session_state.cn_text = text_data
                _generate_ok = False
                with st.status("카드뉴스 생성 중...", expanded=True) as status:
                    st.write("이미지 합성 중...")
                    result_path = generate_card_news(
                        bg_path="./assets/template.png",
                        product_image_url=st.session_state.cn_image_url,
                        text_data=text_data,
                    )
                    if result_path:
                        with open(result_path, "rb") as f:
                            st.session_state.cn_card_bytes = f.read()
                        st.session_state.cn_show_result = True
                        status.update(label="생성 완료!", state="complete", expanded=False)
                        _generate_ok = True
                    else:
                        status.update(label="생성 실패", state="error")
                        st.error("카드뉴스 생성에 실패했습니다.")

                if _generate_ok:
                    st.rerun()

        with col_preview:
            st.markdown('<p style="font-size:0.8rem;font-weight:600;color:#3f3f46;margin-bottom:6px;">미리보기</p>', unsafe_allow_html=True)
            st.markdown(
                '<div style="aspect-ratio:1/1;background:#fafafa;border:1px dashed #e4e4e7;'
                'border-radius:8px;display:flex;align-items:center;justify-content:center;">'
                '<p style="color:#a1a1aa;font-size:0.85rem;">생성 후 여기에 표시됩니다</p>'
                '</div>',
                unsafe_allow_html=True,
            )
