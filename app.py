import streamlit as st
from crawlers import crawl_ppomppu, crawl_algumon, crawl_naver_cafe, crawl_naver_cafe_30786704

st.set_page_config(page_title="실시간 핫딜 통합 크롤러", layout="wide")
st.title("🔥 실시간 핫딜 통합 크롤러")

TABS_CONFIG = [
    ("뽐뿌",       "ppomppu",      crawl_ppomppu),
    ("알구몬",      "algumon",      crawl_algumon),
    ("네이버 카페 1", "naver_cafe_1", crawl_naver_cafe),
    ("네이버 카페 2", "naver_cafe_2", crawl_naver_cafe_30786704),
]

# 세션 상태 초기화
if "data" not in st.session_state:
    st.session_state.data = {key: None for _, key, _ in TABS_CONFIG}

# 실행 버튼
if st.button("🚀 핫딜 정보 추출 시작"):
    with st.spinner("데이터를 가져오는 중입니다..."):
        for _, key, crawl_fn in TABS_CONFIG:
            st.session_state.data[key] = crawl_fn()

# 탭 시스템
tabs = st.tabs([name for name, _, _ in TABS_CONFIG])
for tab, (_, key, _) in zip(tabs, TABS_CONFIG):
    with tab:
        df = st.session_state.data[key]
        if df is None:
            st.info("추출 버튼을 눌러주세요.")
        else:
            st.dataframe(
                df,
                use_container_width=True,
                column_config={"링크": st.column_config.LinkColumn("링크")},
            )
