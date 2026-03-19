import re
import json
import os
import time

import pandas as pd
import requests
import streamlit as st
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from dotenv import load_dotenv
from google import genai

load_dotenv()

# ─── 상수 ────────────────────────────────────────────────
_PC_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

_BROWSER_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
}

_PRICE_PATTERN = re.compile(
    r'[\$￦₩]?\s*[\d,]+(?:\.\d+)?\s*만?\s*(?:원|KRW|달러|USD|\$|￦|₩)',
    re.IGNORECASE,
)

_UI_IMG_SKIP = (
    "logo", "icon", "btn", "button", "banner", "no_face",
    "thumbs", "arrow", "dot", "t.gif", "lazyload",
)

_BODY_SELECTORS = [
    "div.JS_ContentMain",
    "div.post_content", "div.article_content",
    "div.xe_content", "div#post_content",
    "div.view-content", "td.bbsContent",
    "div.fr-view", "div#content_area",
]

# ─── Gemini Rate Limit ───────────────────────────────────
_GEMINI_RPM_LIMIT = 15
_GEMINI_RPD_LIMIT = 1500
_RATE_LIMIT_KEY = "_gemini_call_log"


# ─── 싱글턴 ──────────────────────────────────────────────
_ua: UserAgent | None = None
_gemini_client: genai.Client | None = None


def _get_ua() -> UserAgent:
    global _ua
    if _ua is None:
        _ua = UserAgent()
    return _ua


def _get_gemini_client() -> genai.Client:
    global _gemini_client
    if _gemini_client is None:
        _gemini_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    return _gemini_client


# ─── Rate Limit ──────────────────────────────────────────

def _get_call_log() -> dict[str, list]:
    if _RATE_LIMIT_KEY not in st.session_state:
        st.session_state[_RATE_LIMIT_KEY] = {"minute": [], "day": []}
    return st.session_state[_RATE_LIMIT_KEY]


def _check_gemini_rate_limit() -> tuple[bool, str]:
    now = time.time()
    log = _get_call_log()

    log["minute"] = [t for t in log["minute"] if now - t < 60]
    log["day"]    = [t for t in log["day"]    if now - t < 86400]

    if len(log["minute"]) >= _GEMINI_RPM_LIMIT:
        wait = int(60 - (now - log["minute"][0])) + 1
        return False, f"분당 호출 한도({_GEMINI_RPM_LIMIT}회)에 도달했습니다. {wait}초 후 다시 시도해 주세요."

    if len(log["day"]) >= _GEMINI_RPD_LIMIT:
        wait_h = int((86400 - (now - log["day"][0])) / 3600) + 1
        return False, f"일일 호출 한도({_GEMINI_RPD_LIMIT}회)에 도달했습니다. 약 {wait_h}시간 후 초기화됩니다."

    return True, ""


def _record_gemini_call() -> None:
    now = time.time()
    log = _get_call_log()
    log["minute"].append(now)
    log["day"].append(now)


# ─── HTTP 세션 ───────────────────────────────────────────

def _new_session(extra_headers: dict = None) -> requests.Session:
    session = requests.Session()
    session.headers.update(_BROWSER_HEADERS)
    if extra_headers:
        session.headers.update(extra_headers)
    return session


# ─── 크롤러 ──────────────────────────────────────────────

def _crawl_naver_cafe_api(cafe_id: int, menu_id: int, max_pages: int, cookies: dict) -> pd.DataFrame:
    """네이버 카페 API 공통 크롤링 로직"""
    session = _new_session({
        'accept': 'application/json, text/plain, */*',
        'user-agent': _PC_UA,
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
                link = f"https://cafe.naver.com/ArticleRead.nhn?clubid={cafe_id_}&articleid={article_id}"
                all_articles.append({"제목": subject, "링크": link})

        if page_num < max_pages:
            time.sleep(0.5)

    return pd.DataFrame(all_articles)


@st.cache_data(ttl=600)
def crawl_naver_cafe():
    """네이버 카페 (ID: 12318292, 메뉴: 30) 크롤링"""
    try:
        cookies = {
            'NNB': os.environ.get('NAVER_NNB', ''),
            'NID_AUT': os.environ.get('NAVER_NID_AUT', ''),
            'NID_SES': os.environ.get('NAVER_NID_SES', ''),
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
            'NID_AUT': os.environ.get('NAVER_NID_AUT_2', ''),
            'NID_SES': os.environ.get('NAVER_NID_SES_2', ''),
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
        session = _new_session({"User-Agent": _get_ua().random})

        response = session.get(url, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, "html.parser")
        algu_data = []
        for item in soup.select(".card.bg-base-100"):
            title_tag = item.select_one("h3 a")
            price_tag = item.select_one(".deal-price-text")
            if not title_tag:
                continue

            title = title_tag.get_text(strip=True)
            link = title_tag["href"]
            price = price_tag.get_text(strip=True) if price_tag else "가격 정보 없음"

            if link.startswith("/"):
                link = f"https://www.algumon.com{link}"

            # 카드 내 상품 이미지 URL 수집
            img_tag = item.select_one("img")
            img_url = ""
            if img_tag:
                img_url = img_tag.get("src", "") or img_tag.get("data-src", "") or ""

            algu_data.append({"제목": title, "가격": price, "링크": link, "이미지": img_url})

        return pd.DataFrame(algu_data)
    except Exception as e:
        st.error(f"알구몬 크롤링 에러: {e}")
        return pd.DataFrame()


@st.cache_data(ttl=600)
def crawl_ppomppu():
    """뽐뿌 장터 크롤링"""
    try:
        url = "https://www.ppomppu.co.kr/zboard/zboard.php?id=pmarket"
        session = _new_session({"User-Agent": _PC_UA})

        response = session.get(url, timeout=10)
        response.raise_for_status()
        response.encoding = response.apparent_encoding

        soup = BeautifulSoup(response.text, "html.parser")
        article_list = soup.select("td.list_vspace a.baseList-title") or soup.select("font.list_title")

        ppomppu_data = []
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


# ─── Gemini SNS 카피 변환 ────────────────────────────────

def refine_text_for_sns(raw_title: str, price: str) -> dict:
    """Gemini API로 핫딜 제목을 SNS 카드뉴스용 카피로 변환한다."""
    allowed, msg = _check_gemini_rate_limit()
    if not allowed:
        raise RuntimeError(msg)

    try:
        client = _get_gemini_client()

        price_info = f", 가격: {price}" if price else ""
        prompt = f"""너는 2030 타겟의 트렌디한 인스타그램 쇼핑 채널 마케터야.
아래 핫딜 상품 정보를 SNS 카드뉴스용 카피로 변환해 줘.
반드시 JSON 형식만 반환하고 다른 텍스트는 절대 포함하지 마.

상품 제목: {raw_title}{price_info}

출력 형식:
{{
  "main_copy": "카드뉴스 메인 카피 (15자 이내, 핵심 상품명 위주, 불필요한 쇼핑몰 이름 제거)",
  "sub_copy": "후킹 멘트 (예: '역대급 할인가 등장!', 15자 이내)",
  "caption": "인스타그램 피드 본문용 친근한 설명 2~3줄 및 관련 해시태그 3~5개"
}}"""

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )

        text = response.text.strip()
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

        result = json.loads(text)
        _record_gemini_call()
        return {
            "main_copy": result.get("main_copy", raw_title[:15]),
            "sub_copy": result.get("sub_copy", "놓치면 후회!"),
            "caption": result.get("caption", ""),
        }

    except RuntimeError:
        raise
    except Exception:
        fallback_title = raw_title[:15] if raw_title else "핫딜 상품"
        price_text = f" ({price})" if price else ""
        return {
            "main_copy": fallback_title,
            "sub_copy": price if price else "지금 바로 확인!",
            "caption": f"{raw_title[:50]}{price_text}\n\n#핫딜 #할인 #쇼핑",
        }


# ─── 상세 페이지 정보 추출 ───────────────────────────────

def _parse_price_num(s: str) -> int:
    """가격 문자열을 정수로 변환한다. '129만원' → 1290000"""
    num = re.sub(r'[^\d만]', '', s)
    if '만' in num:
        parts = num.split('만')
        base = int(parts[0]) if parts[0] else 0
        rest = int(parts[1]) if len(parts) > 1 and parts[1] else 0
        return base * 10000 + rest
    return int(re.sub(r'\D', '', num)) if num else 0


def _extract_images(search_root, page_url: str) -> list[str]:
    """BeautifulSoup 노드에서 본문 이미지 URL 리스트를 추출한다."""
    image_urls = []
    seen = set()

    for img in search_root.find_all("img"):
        src = (
            img.get("src") or img.get("data-src")
            or img.get("data-original") or img.get("data-lazy-src") or ""
        )
        if not src:
            continue
        if any(kw in src.lower() for kw in _UI_IMG_SKIP):
            continue
        if src.startswith("//"):
            src = "https:" + src
        elif src.startswith("/"):
            parsed = urlparse(page_url)
            src = f"{parsed.scheme}://{parsed.netloc}{src}"
        if src not in seen:
            seen.add(src)
            image_urls.append(src)

    return image_urls


def _extract_price(search_root) -> str | None:
    """BeautifulSoup 노드에서 가격 정보를 추출한다."""
    text = search_root.get_text(separator=" ")
    matches = _PRICE_PATTERN.findall(text)
    if not matches:
        return None

    candidates = [m for m in matches if _parse_price_num(m) >= 1000]
    if candidates:
        return max(candidates, key=_parse_price_num).strip()
    return None


def extract_detail_info(url: str) -> dict:
    """상세페이지에서 이미지 URL과 가격 정보를 추출한다."""
    headers = {
        "User-Agent": _PC_UA,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
        "Referer": "https://www.google.com/",
    }

    try:
        time.sleep(0.5)
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        response.encoding = response.apparent_encoding

        soup = BeautifulSoup(response.text, "html.parser")

        # 본문 영역 탐색
        search_root = soup
        for sel in _BODY_SELECTORS:
            body = soup.select_one(sel)
            if body:
                search_root = body
                break

        image_urls = _extract_images(search_root, url)

        # img 태그에서 못 찾으면 og:image 메타 태그를 fallback으로 사용
        if not image_urls:
            og_img = soup.find("meta", property="og:image")
            if og_img and og_img.get("content"):
                image_urls = [og_img["content"]]

        price = _extract_price(search_root)

        return {
            "image_url": image_urls[0] if image_urls else None,
            "image_urls": image_urls,
            "price": price,
        }

    except Exception:
        return {"image_url": None, "image_urls": [], "price": None}
