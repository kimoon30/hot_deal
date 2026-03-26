from datetime import datetime
from pathlib import Path
import streamlit as st
from crawlers import crawl_ppomppu, crawl_algumon, crawl_naver_cafe, crawl_naver_cafe_30786704
from crawlers import extract_detail_info, refine_text_for_sns

# ── 페이지 설정 ──────────────────────────────────────────
st.set_page_config(
    page_title="핫딜 레이더",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS 로드 ─────────────────────────────────────────────
_css = (Path(__file__).parent / "styles.css").read_text(encoding="utf-8")
st.markdown(f"<style>{_css}</style>", unsafe_allow_html=True)

# ── 탭 설정 ──────────────────────────────────────────────
TABS_CONFIG = [
    {"name": "뽐뿌",        "key": "ppomppu",      "fn": crawl_ppomppu,             "icon": "🛒"},
    {"name": "알구몬",       "key": "algumon",      "fn": crawl_algumon,             "icon": "🏷️"},
    {"name": "네이버 카페 1", "key": "naver_cafe_1", "fn": crawl_naver_cafe,          "icon": "☕"},
    {"name": "네이버 카페 2", "key": "naver_cafe_2", "fn": crawl_naver_cafe_30786704, "icon": "📌"},
]

# ── Session State 초기화 ─────────────────────────────────
_DEFAULTS = {
    "data": {t["key"]: None for t in TABS_CONFIG},
    "last_updated": None,
    "cn_content_results": [],
    "cn_goto_card_tab": False,
    "_cn_pending_items": [],
    "cn_basket": [],
}
for key, default in _DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ── 헬퍼 함수 ────────────────────────────────────────────

def _add_rows_to_basket(df, selected_rows: list, source_name: str) -> None:
    """선택된 dataframe 행들을 바구니에 추가한다 (URL 중복 제거)."""
    existing_urls = {item["url"] for item in st.session_state.cn_basket}
    for idx in selected_rows:
        row = df.iloc[idx]
        url = row.get("링크") if "링크" in df.columns else None
        title = row.get("제목", "")
        if url and url not in existing_urls:
            item = {"title": title, "url": url, "source": source_name}
            # 이미지 컬럼이 있으면 함께 저장 (알구몬 등)
            if "이미지" in df.columns and row.get("이미지"):
                item["image_url"] = row["이미지"]
            st.session_state.cn_basket.append(item)
            existing_urls.add(url)


def _generate_content(items: list[dict]) -> list[dict]:
    """핫딜 항목 리스트에서 상세 정보 추출 + SNS 카피를 생성하고 결과를 반환한다."""
    results = []
    progress = st.progress(0, text="콘텐츠 생성 중...")
    for i, item in enumerate(items):
        progress.progress(i / len(items), text=f"({i+1}/{len(items)}) {item['title'][:30]}...")
        detail = extract_detail_info(item["url"])

        # 바구니에서 가져온 이미지가 있고 상세 페이지에서 못 가져왔으면 대체
        pre_img = item.get("image_url")
        detail_imgs = detail.get("image_urls", [])
        if not detail_imgs and pre_img:
            detail_imgs = [pre_img]
            detail["image_url"] = pre_img

        try:
            text = refine_text_for_sns(item["title"], detail.get("price", ""))
        except RuntimeError:
            text = {
                "main_copy": item["title"][:15],
                "sub_copy": "지금 바로 확인!",
                "caption": f"{item['title'][:50]}\n\n#핫딜 #할인 #쇼핑",
            }
        results.append({
            "title": item["title"],
            "url": item["url"],
            "image_url": detail.get("image_url"),
            "image_urls": detail_imgs,
            "price": detail.get("price"),
            "main_copy": text.get("main_copy", ""),
            "sub_copy": text.get("sub_copy", ""),
            "caption": text.get("caption", ""),
        })
    progress.progress(1.0, text="완료!")
    progress.empty()
    return results


@st.dialog("콘텐츠 생성")
def _generate_dialog():
    """바로 생성 → 로딩 팝업 → 완료 팝업 → 확인하러 가기 버튼."""
    pending = st.session_state._cn_pending_items
    if pending:
        items = pending[:10]
        st.session_state._cn_pending_items = []
        st.session_state.cn_content_results = _generate_content(items)

    # 생성 완료 상태
    n = len(st.session_state.cn_content_results)
    if n:
        st.success(f"{n}건의 콘텐츠가 생성되었습니다!")
        if st.button("확인하러 가기 →", type="primary", use_container_width=True):
            st.session_state.cn_goto_card_tab = True
            st.rerun()
    else:
        st.error("콘텐츠 생성에 실패했습니다.")
        if st.button("닫기", use_container_width=True):
            st.rerun()


# ── 사이드바 ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("#### 핫딜 레이더")
    st.markdown(
        '<p style="font-size:0.8rem;color:#71717a;margin-top:-8px;">실시간 핫딜 통합 수집기</p>',
        unsafe_allow_html=True,
    )
    st.markdown("---")

    st.markdown(
        '<p style="font-size:0.75rem;font-weight:600;color:#71717a;'
        'text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px;">데이터 소스</p>',
        unsafe_allow_html=True,
    )
    selected_sources = {
        tab["key"]: st.checkbox(f"{tab['icon']} {tab['name']}", value=True, key=f"chk_{tab['key']}")
        for tab in TABS_CONFIG
    }

    st.markdown("---")
    fetch_all = st.button("수집 시작", width="stretch")

    st.markdown("---")
    st.markdown(
        '<p style="font-size:0.75rem;font-weight:600;color:#71717a;'
        'text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px;">수집 현황</p>',
        unsafe_allow_html=True,
    )
    for tab in TABS_CONFIG:
        df = st.session_state.data[tab["key"]]
        if df is None:
            badge = '<span class="badge badge-pending">대기중</span>'
        elif df.empty:
            badge = '<span class="badge badge-empty">없음</span>'
        else:
            badge = f'<span class="badge badge-success">{len(df)}건</span>'
        st.markdown(
            f'<div style="display:flex;justify-content:space-between;align-items:center;'
            f'padding:4px 0;font-size:0.85rem;">'
            f'<span>{tab["icon"]} {tab["name"]}</span>{badge}</div>',
            unsafe_allow_html=True,
        )

    if st.session_state.last_updated:
        st.markdown("---")
        st.caption(f"업데이트: {st.session_state.last_updated}")


# ── 메인 헤더 & 메트릭 ───────────────────────────────────
st.markdown('<p class="page-title">🔥 핫딜 레이더</p>', unsafe_allow_html=True)
st.markdown('<p class="page-desc">실시간 핫딜 정보를 한눈에 모아보세요</p>', unsafe_allow_html=True)

cols = st.columns(len(TABS_CONFIG))
for col, tab in zip(cols, TABS_CONFIG):
    df = st.session_state.data[tab["key"]]
    count = len(df) if df is not None and not df.empty else 0
    with col:
        st.metric(label=f"{tab['icon']} {tab['name']}", value=f"{count}건")

st.markdown("---")

# ── 수집 실행 ────────────────────────────────────────────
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


# ── 탭 ──────────────────────────────────────────────────
tab_labels = [f"{t['icon']} {t['name']}" for t in TABS_CONFIG] + ["✨ 카드뉴스"]
if st.session_state.get("cn_goto_card_tab"):
    st.session_state.cn_goto_card_tab = False
    st.session_state["main_tabs"] = "✨ 카드뉴스"
tabs = st.tabs(tab_labels, key="main_tabs", on_change="rerun")

# ── 핫딜 탭 ─────────────────────────────────────────────
for tab_ui, tab_cfg in zip(tabs[:-1], TABS_CONFIG):
    with tab_ui:
        df = st.session_state.data[tab_cfg["key"]]

        if df is None:
            st.info("사이드바에서 **수집 시작** 버튼을 눌러주세요.", icon="ℹ️")
            continue
        if df.empty:
            st.warning("수집된 데이터가 없습니다. 다시 시도해 주세요.", icon="⚠️")
            continue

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
            selection_mode="multi-row",
            key=f"df_{tab_cfg['key']}",
        )

        selected_rows = selection.selection.rows
        if not selected_rows:
            continue

        n = len(selected_rows)
        basket_count = len(st.session_state.cn_basket)
        st.markdown("---")

        ac_left, ac_right = st.columns([4, 2])
        with ac_left:
            st.markdown(
                f'<p style="font-size:0.85rem;color:#3f3f46;margin:0;">'
                f'<span class="badge badge-success">{n}건 선택됨</span>'
                f'{f" · 바구니 {basket_count}건" if basket_count else ""}</p>',
                unsafe_allow_html=True,
            )
        with ac_right:
            btn_cols = st.columns(2)
            with btn_cols[0]:
                if st.button("선택 담기", key=f"add_basket_{tab_cfg['key']}", type="secondary", use_container_width=True):
                    _add_rows_to_basket(df, selected_rows, tab_cfg["name"])
                    st.rerun()
            with btn_cols[1]:
                if st.button("바로 생성 →", key=f"to_card_{tab_cfg['key']}", type="primary", use_container_width=True):
                    _add_rows_to_basket(df, selected_rows, tab_cfg["name"])
                    if st.session_state.cn_basket:
                        st.session_state._cn_pending_items = st.session_state.cn_basket[:10]
                        st.session_state.cn_basket = []
                        st.session_state.cn_content_results = []
                        _generate_dialog()


# ── 카드뉴스 콘텐츠 탭 ──────────────────────────────────
with tabs[-1]:
    st.markdown(
        '<p style="font-size:1rem;font-weight:600;margin-bottom:4px;">카드뉴스 콘텐츠</p>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p style="font-size:0.825rem;color:#71717a;margin-bottom:1.25rem;">'
        '핫딜 탭에서 게시글을 선택한 뒤 콘텐츠를 생성하세요. (최대 10건)</p>',
        unsafe_allow_html=True,
    )

    # ── 선택 바구니 ──────────────────────────────────────
    basket = st.session_state.cn_basket
    if basket:
        st.markdown(
            f'<p style="font-size:0.8rem;font-weight:600;color:#3f3f46;margin-bottom:6px;">'
            f'선택 바구니 <span class="badge badge-success">{len(basket)}건</span></p>',
            unsafe_allow_html=True,
        )
        for bi, b_item in enumerate(basket):
            b_col_text, b_col_del = st.columns([8, 1])
            with b_col_text:
                title_preview = b_item["title"][:50] + ("…" if len(b_item["title"]) > 50 else "")
                st.markdown(
                    f'<p style="font-size:0.82rem;color:#3f3f46;margin:2px 0;">'
                    f'<span style="color:#71717a;">[{b_item.get("source", "")}]</span> '
                    f'{title_preview}</p>',
                    unsafe_allow_html=True,
                )
            with b_col_del:
                if st.button("✕", key=f"basket_del_{bi}", type="secondary"):
                    st.session_state.cn_basket.pop(bi)
                    st.rerun()

        basket_actions = st.columns([1, 1, 4])
        with basket_actions[0]:
            if st.button("콘텐츠 생성", type="primary", key="basket_generate", use_container_width=True):
                st.session_state._cn_pending_items = basket[:10]
                st.session_state.cn_basket = []
                st.session_state.cn_content_results = []
                _generate_dialog()
        with basket_actions[1]:
            if st.button("전체 삭제", type="secondary", key="basket_clear", use_container_width=True):
                st.session_state.cn_basket = []
                st.rerun()

        st.markdown("---")

    # ── 결과 카드 표시 ───────────────────────────────────
    results = st.session_state.cn_content_results
    if not results:
        st.info("핫딜 탭에서 게시글을 선택하고 **콘텐츠 생성 →** 버튼을 눌러주세요.", icon="ℹ️")
    else:
        col_header, col_reset = st.columns([5, 1])
        with col_header:
            st.markdown(
                f'<p style="font-size:0.85rem;color:#3f3f46;">'
                f'<span class="badge badge-success">{len(results)}건 생성 완료</span></p>',
                unsafe_allow_html=True,
            )
        with col_reset:
            if st.button("초기화", type="secondary", key="cn_reset"):
                st.session_state.cn_content_results = []
                st.rerun()

        for i, r in enumerate(results):
            with st.container(border=True):
                title_preview = r["title"][:60] + ("…" if len(r["title"]) > 60 else "")
                st.markdown(
                    f'<p style="font-size:0.9rem;font-weight:600;margin-bottom:0.5rem;">'
                    f'{i+1}. <a href="{r["url"]}" target="_blank" '
                    f'style="color:#09090b;text-decoration:underline;">{title_preview}</a></p>',
                    unsafe_allow_html=True,
                )

                col_img, col_text = st.columns([1, 2], gap="medium")

                with col_img:
                    imgs = r.get("image_urls", [])
                    if imgs:
                        if len(imgs) > 1:
                            idx = st.slider(
                                f"이미지 ({len(imgs)}장)",
                                min_value=1, max_value=len(imgs), value=1,
                                key=f"img_slider_{i}",
                                label_visibility="collapsed",
                            )
                            st.caption(f"{idx} / {len(imgs)}")
                        else:
                            idx = 1
                        try:
                            st.image(imgs[idx - 1], use_container_width=True)
                        except Exception:
                            st.markdown(
                                '<div style="padding:1rem;background:#fafafa;border:1px dashed #e4e4e7;'
                                'border-radius:8px;text-align:center;">'
                                '<p style="color:#a1a1aa;font-size:0.85rem;">이미지 로딩 실패</p></div>',
                                unsafe_allow_html=True,
                            )
                    else:
                        st.markdown(
                            '<div style="padding:1rem;background:#fafafa;border:1px dashed #e4e4e7;'
                            'border-radius:8px;text-align:center;">'
                            '<p style="color:#a1a1aa;font-size:0.85rem;">이미지 없음</p></div>',
                            unsafe_allow_html=True,
                        )
                    if r.get("price"):
                        st.markdown(
                            f'<p style="font-size:1.1rem;font-weight:700;color:#e11d48;'
                            f'text-align:center;margin-top:0.5rem;">{r["price"]}</p>',
                            unsafe_allow_html=True,
                        )

                with col_text:
                    _LABEL_STYLE = (
                        'font-size:0.72rem;font-weight:600;color:#71717a;'
                        'text-transform:uppercase;letter-spacing:0.05em;margin-bottom:2px;'
                    )
                    st.markdown(f'<p style="{_LABEL_STYLE}">메인 카피</p>', unsafe_allow_html=True)
                    st.code(r["main_copy"], language=None)

                    st.markdown(f'<p style="{_LABEL_STYLE}">서브 카피</p>', unsafe_allow_html=True)
                    st.code(r["sub_copy"], language=None)

                    st.markdown(f'<p style="{_LABEL_STYLE}">캡션 (인스타 본문 + 해시태그)</p>', unsafe_allow_html=True)
                    st.code(r["caption"], language=None)
