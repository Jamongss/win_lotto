#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""generate_icon.py - 빌드 시 앱 아이콘(.ico) 생성 스크립트.

주황색 로또 공 + 중앙 "7" 텍스트를 Pillow로 그려
multi-size ICO 파일(app_icon.ico)을 생성한다.
build.bat 에서 PyInstaller 실행 직전에 호출된다.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """HEX 색상 문자열을 RGB 정수 튜플로 변환한다.

    Args:
        hex_color (str): '#RRGGBB' 형식의 색상 문자열.

    Returns:
        tuple[int, int, int]: (R, G, B) 정수 튜플.
    """
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def create_lotto_ball_icon(size: int) -> Image.Image:
    """주황 로또 공 아이콘 이미지를 생성한다.

    Args:
        size (int): 정사각형 이미지의 한 변 픽셀 수.

    Returns:
        Image.Image: RGBA PIL 이미지.
    """
    ball_color = "#FF8C00"  # BALL_COLORS['orange']['bg']와 동일
    text_color = "#FFFFFF"

    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    r, g, b = _hex_to_rgb(ball_color)
    margin = max(2, size // 16)

    # 원형 공 배경
    draw.ellipse(
        [margin, margin, size - margin, size - margin],
        fill=(r, g, b, 255),
    )

    # 중앙 하이라이트 (광택 효과)
    highlight_margin = size // 4
    highlight_size = size // 4
    draw.ellipse(
        [
            highlight_margin,
            highlight_margin,
            highlight_margin + highlight_size,
            highlight_margin + highlight_size,
        ],
        fill=(255, 255, 255, 80),
    )

    # 중앙 숫자 "7" 텍스트
    font_size = max(8, int(size * 0.40))
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except (OSError, IOError):
        font = ImageFont.load_default()

    tr, tg, tb = _hex_to_rgb(text_color)
    draw.text(
        (size // 2, size // 2),
        "7",
        fill=(tr, tg, tb, 255),
        font=font,
        anchor="mm",
    )

    return img


def main() -> None:
    """multi-size .ico 파일을 생성하고 app_icon.ico로 저장한다."""
    sizes = [16, 24, 32, 48, 64, 128, 256]
    base = create_lotto_ball_icon(256)
    out_path = Path(__file__).parent / "app_icon.ico"
    base.save(
        out_path,
        format="ICO",
        sizes=[(s, s) for s in sizes],
    )
    print(f"[generate_icon] wrote {out_path}")


if __name__ == "__main__":
    main()
