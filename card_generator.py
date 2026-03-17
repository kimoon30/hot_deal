"""
3단계: 카드뉴스 이미지 자동 합성 모듈
Pillow를 사용하여 템플릿 위에 상품 이미지와 텍스트를 합성한다.
"""

import io
import requests
from PIL import Image, ImageDraw, ImageFont

# ─── 경로 설정 (필요 시 수정) ──────────────────────────────
FONT_PATH_BOLD   = "./assets/Pretendard-Bold.ttf"
FONT_PATH_REGULAR = "./assets/Pretendard－R.ttf"
OUTPUT_PATH      = "./output_card.png"

# ─── 레이아웃 설정 (값을 수정해 템플릿에 맞게 조정) ─────────
CANVAS_SIZE = (1080, 1080)          # 배경 캔버스 크기

# 상품 이미지 배치
PRODUCT_IMG_MAX_SIZE = (648, 648)   # 전체 너비의 약 60%
PRODUCT_IMG_CENTER   = (540, 480)   # 이미지 중심 좌표 (x, y)

# 텍스트 가운데 정렬 기준 x 범위 (시작x, 끝x)
TEXT_CENTER_X_RANGE = (40, 1040)

# sub_copy 설정
SUB_FONT_SIZE  = 36
SUB_COLOR      = (255, 255, 255)    # 흰색
SUB_Y          = 860                # 텍스트 상단 y 좌표

# main_copy 설정
MAIN_FONT_SIZE = 60
MAIN_COLOR     = (255, 255, 255)    # 흰색
MAIN_Y         = 910

# price 설정
PRICE_FONT_SIZE = 48
PRICE_COLOR     = (255, 80, 80)     # 강조 빨강
PRICE_Y         = 990


# ─── 내부 헬퍼 ────────────────────────────────────────────

def _load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    """폰트를 불러온다. 실패 시 기본 폰트로 대체한다."""
    try:
        return ImageFont.truetype(path, size)
    except (IOError, OSError):
        return ImageFont.load_default()


def _center_x(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont,
               x_start: int, x_end: int) -> int:
    """가로 범위(x_start~x_end) 기준 가운데 정렬된 시작 x를 반환한다."""
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    center = (x_start + x_end) // 2
    return center - text_width // 2


def _download_image(url: str) -> Image.Image | None:
    """URL에서 이미지를 다운로드해 PIL Image로 반환한다."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Referer": "https://www.google.com/",
    }
    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()
    return Image.open(io.BytesIO(response.content))


def _paste_product_image(canvas: Image.Image, product_img: Image.Image) -> None:
    """상품 이미지를 리사이징 후 캔버스 지정 위치에 합성한다."""
    # thumbnail은 비율 유지하며 최대 크기 내로 축소
    product_img.thumbnail(PRODUCT_IMG_MAX_SIZE, Image.LANCZOS)

    # PNG 투명도(Alpha) 처리
    if product_img.mode in ("RGBA", "LA"):
        paste_img = product_img
    else:
        paste_img = product_img.convert("RGBA")

    # 중심 좌표 기준으로 붙여넣기 위치 계산
    cx, cy = PRODUCT_IMG_CENTER
    w, h = paste_img.size
    paste_x = cx - w // 2
    paste_y = cy - h // 2

    # RGBA 이미지는 알파 채널을 마스크로 사용
    canvas.paste(paste_img, (paste_x, paste_y), mask=paste_img.split()[3])


# ─── 메인 함수 ───────────────────────────────────────────

def generate_card_news(bg_path: str, product_image_url: str, text_data: dict) -> str | None:
    """
    템플릿 이미지 위에 상품 이미지와 텍스트를 합성해 카드뉴스를 생성한다.

    Args:
        bg_path:           배경 템플릿 이미지 경로 (1080×1080 권장)
        product_image_url: 상품 이미지 URL
        text_data:         {'main_copy': str, 'sub_copy': str, 'price': str}

    Returns:
        저장된 파일 경로(str) 또는 실패 시 None
    """
    # ── 1. 배경 캔버스 준비 ──────────────────────────────
    try:
        canvas = Image.open(bg_path).convert("RGBA")
        canvas = canvas.resize(CANVAS_SIZE, Image.LANCZOS)
    except (IOError, OSError) as e:
        print(f"[card_generator] 배경 이미지 로드 실패: {e} → 단색 배경으로 대체")
        canvas = Image.new("RGBA", CANVAS_SIZE, (30, 30, 30, 255))

    # ── 2. 상품 이미지 합성 ──────────────────────────────
    try:
        product_img = _download_image(product_image_url)
        _paste_product_image(canvas, product_img)
    except Exception as e:
        print(f"[card_generator] 상품 이미지 다운로드/합성 실패: {e}")
        # 이미지 없이 텍스트만 합성해 계속 진행

    # ── 3. 텍스트 합성 ───────────────────────────────────
    try:
        font_sub   = _load_font(FONT_PATH_REGULAR, SUB_FONT_SIZE)
        font_main  = _load_font(FONT_PATH_BOLD,    MAIN_FONT_SIZE)
        font_price = _load_font(FONT_PATH_BOLD,    PRICE_FONT_SIZE)
    except Exception as e:
        print(f"[card_generator] 폰트 로드 실패: {e}")
        return None

    draw = ImageDraw.Draw(canvas)
    x_start, x_end = TEXT_CENTER_X_RANGE

    # sub_copy
    sub_text = str(text_data.get("sub_copy", ""))
    if sub_text:
        sx = _center_x(draw, sub_text, font_sub, x_start, x_end)
        draw.text((sx, SUB_Y), sub_text, font=font_sub, fill=SUB_COLOR)

    # main_copy
    main_text = str(text_data.get("main_copy", ""))
    if main_text:
        mx = _center_x(draw, main_text, font_main, x_start, x_end)
        draw.text((mx, MAIN_Y), main_text, font=font_main, fill=MAIN_COLOR)

    # price
    price_text = str(text_data.get("price", ""))
    if price_text:
        px = _center_x(draw, price_text, font_price, x_start, x_end)
        draw.text((px, PRICE_Y), price_text, font=font_price, fill=PRICE_COLOR)

    # ── 4. 저장 ──────────────────────────────────────────
    try:
        final = canvas.convert("RGB")
        final.save(OUTPUT_PATH, format="PNG")
        print(f"[card_generator] 카드뉴스 저장 완료: {OUTPUT_PATH}")
        return OUTPUT_PATH
    except Exception as e:
        print(f"[card_generator] 이미지 저장 실패: {e}")
        return None


# ─── 직접 실행 테스트 ─────────────────────────────────────
if __name__ == "__main__":
    sample_text_data = {
        "main_copy": "에어팟 프로 2세대",
        "sub_copy": "역대급 할인가 등장!",
        "price": "289,000원",
    }
    sample_image_url = (
        "https://store.storeimages.cdn-apple.com/4982/as-images.apple.com/"
        "is/MQD83?wid=400&hei=400&fmt=jpeg&qlt=95"
    )
    result = generate_card_news(
        bg_path="./assets/template.png",
        product_image_url=sample_image_url,
        text_data=sample_text_data,
    )
    print("결과:", result)
