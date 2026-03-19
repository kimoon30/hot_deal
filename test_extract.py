# -*- coding: utf-8 -*-
"""
extract_detail_info() 함수 동작 검증 스크립트

실행 방법:
    python test_extract.py
"""

import sys
import re
import requests
from bs4 import BeautifulSoup

# Windows 콘솔 UTF-8 출력 설정
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from crawlers import extract_detail_info

# ── 테스트 케이스 ──────────────────────────────────────────────────
TEST_CASES = [
    {
        "label": "뽐뿌 정상 게시물 - TV 핫딜 (이미지 + 가격 있음 예상)",
        "url": "https://www.ppomppu.co.kr/zboard/view.php?id=pmarket&page=1&divpage=60&no=301630",
    },
    {
        "label": "뽐뿌 정상 게시물 - 노트북 핫딜 (이미지 + 가격 있음 예상)",
        "url": "https://www.ppomppu.co.kr/zboard/view.php?id=pmarket&page=1&divpage=60&no=301627",
    },
    {
        "label": "알구몬 랭킹 페이지 (이미지 있음 예상, 가격 패턴 미지수)",
        "url": "https://www.algumon.com/n/deal/rank",
    },
    {
        "label": "존재하지 않는 게시물 (404/오류 → None 반환 예상)",
        "url": "https://www.ppomppu.co.kr/zboard/view.php?id=pmarket&no=999999999",
    },
]

_PC_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

PRICE_PATTERN = re.compile(
    r'[\$\uffe6\u20a9]?\s*[\d,]+\s*(?:\uc6d0|KRW|\ub2ec\ub7ec|USD|\$|\uffe6|\u20a9)',
    re.IGNORECASE,
)


def _debug_hint(result: dict, url: str) -> list[str]:
    """None 항목에 대한 원인 추정 메시지 리스트를 반환한다."""
    hints = []

    needs_recheck = result["image_url"] is None

    if needs_recheck:
        try:
            r = requests.get(url, headers={"User-Agent": _PC_UA}, timeout=8)
            status = r.status_code

            if status == 403:
                hints.append("image_url=None → 403 접속 차단 (봇 필터링)")
            elif status == 404:
                hints.append("image_url=None → 404 페이지 없음 (삭제된 게시물)")
            elif status != 200:
                hints.append(f"image_url=None → HTTP {status} 응답")
            else:
                soup = BeautifulSoup(r.text, "html.parser")
                all_imgs = soup.find_all("img")
                if not all_imgs:
                    hints.append("image_url=None → 본문에 <img> 태그 자체가 없음")
                else:
                    # 본문 셀렉터 매칭 여부 확인
                    body_selectors = [
                        "div.post_content", "div.article_content", "div.xe_content",
                        "div#post_content", "div.view-content", "td.bbsContent",
                        "div.fr-view", "div#content_area",
                    ]
                    matched = any(soup.select_one(s) for s in body_selectors)
                    if not matched:
                        hints.append(
                            f"image_url=None → 전체 페이지에 <img> {len(all_imgs)}개 존재하나 "
                            "본문 셀렉터 미매칭 → 루트 탐색에서도 src 속성 누락일 가능성"
                        )
                    else:
                        hints.append("image_url=None → 본문 영역 내 <img> src/data-src 속성 없음")

        except requests.exceptions.Timeout:
            hints.append("image_url=None → 요청 타임아웃 (10s 초과)")
        except requests.exceptions.ConnectionError:
            hints.append("image_url=None → 네트워크 연결 오류")
        except Exception as e:
            hints.append(f"image_url=None → 예외 발생: {e}")

    if result["price"] is None:
        hints.append("price=None → 본문 텍스트에서 '숫자+원/만원/KRW/달러/$' 정규식 패턴 미매칭 (게시물에 가격 미기재 가능성 있음)")

    return hints


def main():
    print()
    print("=" * 62)
    print("  extract_detail_info() 기능 검증 테스트")
    print("=" * 62)
    print()

    pass_count = 0
    fail_count = 0

    for idx, case in enumerate(TEST_CASES, start=1):
        url   = case["url"]
        label = case["label"]

        print(f"[TEST {idx}] {label}")
        print(f"  URL : {url}")

        result = extract_detail_info(url)

        img   = result.get("image_url")
        price = result.get("price")

        print(f"  결과: {result}")

        hints = _debug_hint(result, url)
        if hints:
            print("  [디버그 힌트]")
            for h in hints:
                print(f"    - {h}")
            fail_count += 1
        else:
            print("  >> 두 항목 모두 정상 추출")
            pass_count += 1

        print()

    total = len(TEST_CASES)
    print("=" * 62)
    print(f"  결과 요약: {pass_count}/{total} 완전 성공 / {fail_count}/{total} 부분·전체 실패")
    print("=" * 62)
    print()


if __name__ == "__main__":
    main()
