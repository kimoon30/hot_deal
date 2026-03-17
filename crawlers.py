import pandas as pd
import streamlit as st
import requests
import time
from bs4 import BeautifulSoup
from fake_useragent import UserAgent

_ua = UserAgent()

_BROWSER_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
}


def _new_session(extra_headers: dict = None) -> requests.Session:
    session = requests.Session()
    session.headers.update(_BROWSER_HEADERS)
    if extra_headers:
        session.headers.update(extra_headers)
    return session


def _crawl_naver_cafe_api(cafe_id: int, menu_id: int, max_pages: int, cookies: dict) -> pd.DataFrame:
    """네이버 카페 API 공통 크롤링 로직"""
    session = _new_session({
        'accept': 'application/json, text/plain, */*',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'referer': f'https://cafe.naver.com/f-e/cafes/{cafe_id}/menus/{menu_id}',
        'x-cafe-product': 'pc',
    })
    session.cookies.update(cookies)

    url = f'https://apis.naver.com/cafe-web/cafe-boardlist-api/v1/cafes/{cafe_id}/menus/{menu_id}/articles'
    all_articles = []

    for page_num in range(1, max_pages + 1):
        params = {'page': str(page_num), 'pageSize': '15', 'sortBy': 'TIME', 'viewType': 'L'}
        response = session.get(url, params=params, timeout=10)
        response.raise_for_status()

        articles = response.json().get("result", {}).get("articleList", [])
        for article in articles:
            item = article.get("item", {})
            subject = item.get("subject")
            article_id = item.get("articleId")
            cafe_id_ = item.get("cafeId")

            if subject and article_id:
                link = f"https://cafe.naver.com/ca-fe/cafes/{cafe_id_}/articles/{article_id}"
                all_articles.append({"제목": subject, "링크": link})

        if page_num < max_pages:
            time.sleep(0.5)

    return pd.DataFrame(all_articles)


@st.cache_data(ttl=600)
def crawl_naver_cafe():
    """네이버 카페 (ID: 12318292, 메뉴: 30) 크롤링"""
    try:
        cookies = {
            'NNB': 'N5OOYEYUUDDWQ',
            'NID_AUT': 'MBdo+/u1blgrdJ4VMU7hQmL4NV0QJKHPWiGaHY4w...',
            'NID_SES': 'AAABm4giMeoN14fOZ6CuH7p+cI3rnwdegNFNKvlox...',
        }
        return _crawl_naver_cafe_api(cafe_id=12318292, menu_id=30, max_pages=1, cookies=cookies)
    except Exception as e:
        st.error(f"네이버 카페 크롤링 에러: {e}")
        return pd.DataFrame()


@st.cache_data(ttl=600)
def crawl_naver_cafe_30786704():
    """네이버 카페 (ID: 30786704, 메뉴: 21) 크롤링"""
    try:
        cookies = {
            'NID_AUT': 'MBdo+/u1blgrdJ4VMU7hQmL4NV0QJKHPWiGaHY4w+1YbG1ptVVpYgtkKSePybPxQ',
            'NID_SES': 'AAABjh562/MRUsrYexMGEBELZzob2TDAGFN7hmg/30KDeNmnxfdYjyTyY5uketg6DqCNyavyb9ehsTuow5Rpp7l8hcaT8pwsrjdEZQgtkTwZsgQVQ4sa7EeWP4/IimdG4EvAe/FcZS2Sqj1/ftZRHFNW3dpb9wS+NSTKNXeoqRQooUBxM4ZQwoSVSGHOG+Uc6m+Q7RoAGg2yl9q3nSBUQBfpfsEFAMEzWNGSBq7nbq8RrUznLNykbQDNXaSHJm/NvEMXdHxpZTXfOZJnEP0/UMBNh9tB8gw3Y3Fu/RHTYyrCr5DJzlZ9g2byVOGQPJ7mXsfSdAlWz2Cvhh8NaJd7MiDpPDtmhJCwciFhiKFolfCIFVRGC6NYrxv4LB3dIFEbETwoIwrMgNacUJKW0hrZyvQRdV64/0O11B6KjfZaMOhDwWrnewIZr3guy2Wf+PD3p7IppomibPgOlzTO0XY4TnDxNvoItdAdPIEV95pEVwxDwQAbLPNI04IX6fAgAaVBuupCmdqEKUrS/D4xgI0B0p8AOm4=',
        }
        return _crawl_naver_cafe_api(cafe_id=30786704, menu_id=21, max_pages=1, cookies=cookies)
    except Exception as e:
        st.error(f"네이버 카페(30786704) 크롤링 에러: {e}")
        return pd.DataFrame()


@st.cache_data(ttl=600)
def crawl_algumon():
    """알구몬 실시간 랭킹 크롤링"""
    try:
        url = "https://www.algumon.com/n/deal/rank"
        session = _new_session({"User-Agent": _ua.random})
        algu_data = []

        response = session.get(url, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, "html.parser")
        for item in soup.select(".card.bg-base-100"):
            title_tag = item.select_one("h3 a")
            price_tag = item.select_one(".deal-price-text")

            if title_tag:
                title = title_tag.get_text(strip=True)
                link = title_tag["href"]
                price = price_tag.get_text(strip=True) if price_tag else "가격 정보 없음"

                if link.startswith("/"):
                    link = f"https://www.algumon.com{link}"

                algu_data.append({"제목": title, "가격": price, "링크": link})

        return pd.DataFrame(algu_data)
    except Exception as e:
        st.error(f"알구몬 크롤링 에러: {e}")
        return pd.DataFrame()


_PC_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"

@st.cache_data(ttl=600)
def crawl_ppomppu():
    """뽐뿌 장터 크롤링"""
    try:
        url = "https://www.ppomppu.co.kr/zboard/zboard.php?id=pmarket"
        session = _new_session({"User-Agent": _PC_UA})
        ppomppu_data = []

        response = session.get(url, timeout=10)
        response.raise_for_status()
        response.encoding = response.apparent_encoding

        soup = BeautifulSoup(response.text, "html.parser")
        article_list = soup.select("td.list_vspace a.baseList-title") or soup.select("font.list_title")

        for tag in article_list[1:]:
            title = tag.get_text(strip=True)
            link = tag.get("href")

            if link and not link.startswith("http"):
                link = f"https://www.ppomppu.co.kr/zboard/{link}"

            ppomppu_data.append({"제목": title, "링크": link})

        return pd.DataFrame(ppomppu_data)
    except Exception as e:
        st.error(f"뽐뿌 크롤링 에러: {e}")
        return pd.DataFrame()
