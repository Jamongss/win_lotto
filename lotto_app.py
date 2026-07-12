#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Lotto GUI 앱 메인 모듈.

customtkinter 기반 Windows GUI 앱.
기존 Lotto 클래스를 재활용하며 Glass 다크 테마 + 실제 로또 공 색상을 적용한다.
"""

from __future__ import annotations

import importlib.machinery
import os
import sys
import threading
import tkinter as tk
from datetime import datetime
from typing import Optional

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont, ImageTk

from cfg import config
from lib.single_instance import SingleInstanceGuard

__author__ = "Jamong"
__version__ = "2.2.1"


# ---------------------------------------------------------------------------
# 유틸리티 함수
# ---------------------------------------------------------------------------


def _get_bundle_dir() -> str:
    """PyInstaller --onefile 번들 내부 임시 폴더 경로 반환.

    번들 환경: sys._MEIPASS (lotto, cfg/, lib/ 등 번들 파일 위치)
    일반 환경: 스크립트 위치

    Returns:
        str: 번들 내부 디렉토리 절대 경로.
    """
    if getattr(sys, "frozen", False):
        return sys._MEIPASS  # type: ignore[attr-defined]
    return os.path.dirname(os.path.abspath(__file__))


def _get_runtime_dir() -> str:
    """data/, logs/ 등 런타임 데이터를 읽고 쓸 디렉토리 경로 반환.

    번들 환경: exe 파일이 있는 폴더 (설치 위치)
    일반 환경: 스크립트 위치

    Returns:
        str: 런타임 데이터 디렉토리 절대 경로.
    """
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def _load_lotto_module() -> object:
    """확장자 없는 lotto 파일을 동적으로 import한다.

    번들 환경에서는 sys._MEIPASS 안에 lotto 파일이 위치한다.

    Returns:
        object: 로드된 lotto 모듈 객체.

    Raises:
        FileNotFoundError: lotto 파일이 존재하지 않을 때.
        ImportError: 모듈 로드에 실패했을 때.
    """
    lotto_path = os.path.join(_get_bundle_dir(), "lotto")
    if not os.path.exists(lotto_path):
        raise FileNotFoundError(f"lotto 파일을 찾을 수 없습니다: {lotto_path}")
    try:
        loader = importlib.machinery.SourceFileLoader("lotto_module", lotto_path)
        module = loader.load_module()  # noqa: W0212
        return module
    except Exception as exc:
        raise ImportError(f"lotto 모듈 로드 실패: {exc}") from exc


def _get_ball_color(num: int) -> tuple[str, str]:
    """번호 범위에 따라 로또 공 배경색과 글자색을 반환한다.

    Args:
        num (int): 로또 번호 (1~45).

    Returns:
        tuple[str, str]: (배경색 HEX, 글자색 HEX).
    """
    for palette in config.BALL_COLORS.values():
        lo, hi = palette["range"]
        if lo <= num <= hi:
            return palette["bg"], palette["fg"]
    return "#9E9E9E", "#000000"


# ---------------------------------------------------------------------------
# LottoBall 위젯
# ---------------------------------------------------------------------------


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """HEX 색상 문자열을 RGB 튜플로 변환한다.

    Args:
        hex_color (str): '#RRGGBB' 형식의 색상 문자열.

    Returns:
        tuple[int, int, int]: (R, G, B) 값.
    """
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    """(R,G,B) 튜플을 '#RRGGBB' 문자열로 변환한다."""
    r, g, b = rgb
    return f"#{r:02X}{g:02X}{b:02X}"


def _render_emoji_image(
    emoji: str,
    size: int,
    parent_bg: str,
    scale: int = 2,
) -> Optional[ImageTk.PhotoImage]:
    """이모지 1개를 컬러로 렌더링하여 PhotoImage 로 반환한다.

    PIL 은 Segoe UI Emoji (Windows 내장 컬러 이모지 폰트) 의 COLR/CPAL 을
    읽어 컬러 글리프를 그려준다. tkinter Label 은 이 이미지를 통해 컬러
    이모지를 표시할 수 있다 (Tk 자체는 컬러 이모지를 지원하지 않음).

    Args:
        emoji (str): 렌더링할 이모지 문자.
        size (int): 최종 이미지 크기 (픽셀, 정사각).
        parent_bg (str): 부모 위젯 배경 HEX (이미지 배경으로 사용).
        scale (int): 슈퍼샘플링 배율 (컬러 이모지 비트맵은 2배면 충분).

    Returns:
        ImageTk.PhotoImage | None: 렌더링된 이미지. 컬러 이모지 폰트를
            찾지 못하면 None 반환.
    """
    # Windows 컬러 이모지 폰트 우선, Linux 폴백은 Noto Color Emoji
    color_emoji_fonts = (
        "C:/Windows/Fonts/seguiemj.ttf",
        "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
        "/Library/Fonts/Apple Color Emoji.ttc",
        "/System/Library/Fonts/Apple Color Emoji.ttc",
    )

    hi = size * scale
    # 컬러 이모지 비트맵 크기는 고정 (예: Segoe UI Emoji 는 기본 137px)
    # PIL 이 내부에서 스케일링하되, 요청 크기를 hi 로 줘야 선명해진다
    font = None
    for path in color_emoji_fonts:
        try:
            font = ImageFont.truetype(path, hi, layout_engine=ImageFont.Layout.RAQM)
            break
        except (IOError, OSError, AttributeError):
            try:
                font = ImageFont.truetype(path, hi)
                break
            except (IOError, OSError):
                continue

    if font is None:
        return None

    parent_rgb = _hex_to_rgb(parent_bg)
    img = Image.new("RGBA", (hi, hi), parent_rgb + (255,))
    draw = ImageDraw.Draw(img)

    # embedded_color=True 가 COLR/CPAL 또는 CBDT/CBLC 테이블을 사용하도록 함
    try:
        bbox = draw.textbbox((0, 0), emoji, font=font, embedded_color=True)
    except TypeError:
        # 구버전 PIL
        bbox = draw.textbbox((0, 0), emoji, font=font)

    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = (hi - tw) // 2 - bbox[0]
    ty = (hi - th) // 2 - bbox[1]

    try:
        draw.text((tx, ty), emoji, font=font, embedded_color=True)
    except TypeError:
        draw.text((tx, ty), emoji, font=font)

    img = img.resize((size, size), Image.LANCZOS)
    return ImageTk.PhotoImage(img)


def _temperature_to_color(temperature: Optional[float]) -> str:
    """섭씨 기온을 배지 배경색(HEX) 으로 변환한다.

    config.TEMP_COLOR_STOPS 의 (temp, color) 스톱들을 선형 보간한다.
    극값을 벗어나면 양끝 색상을 그대로 사용.

    Args:
        temperature (float | None): 섭씨 기온. None 이면 중립 회색 반환.

    Returns:
        str: '#RRGGBB' 형식의 HEX 색상.
    """
    if temperature is None:
        return "#4A5568"

    stops = config.TEMP_COLOR_STOPS
    if temperature <= stops[0][0]:
        return stops[0][1]
    if temperature >= stops[-1][0]:
        return stops[-1][1]

    for i in range(len(stops) - 1):
        t_lo, c_lo = stops[i]
        t_hi, c_hi = stops[i + 1]
        if t_lo <= temperature <= t_hi:
            ratio = (temperature - t_lo) / (t_hi - t_lo) if t_hi != t_lo else 0.0
            rgb_lo = _hex_to_rgb(c_lo)
            rgb_hi = _hex_to_rgb(c_hi)
            mixed = tuple(
                int(round(rgb_lo[k] + (rgb_hi[k] - rgb_lo[k]) * ratio))
                for k in range(3)
            )
            return _rgb_to_hex(mixed)
    return stops[-1][1]


def _render_ball_image(
    num: int,
    size: int,
    parent_bg: str,
    scale: int = 4,
) -> ImageTk.PhotoImage:
    """PIL로 고해상도 공 이미지를 렌더링 후 축소하여 부드러운 원을 만든다.

    Args:
        num (int): 표시할 번호. 0이면 빈 회색 공.
        size (int): 최종 출력 크기(픽셀).
        parent_bg (str): 배경 HEX 색상 (투명 처리용).
        scale (int): 슈퍼샘플링 배율. 높을수록 부드럽다.

    Returns:
        ImageTk.PhotoImage: tkinter에 바로 사용 가능한 이미지.
    """
    hi = size * scale
    bg_rgb = _hex_to_rgb(parent_bg)

    if num > 0:
        ball_hex, fg_hex = _get_ball_color(num)
    else:
        ball_hex, fg_hex = "#484F58", "#8B949E"

    ball_rgb = _hex_to_rgb(ball_hex)
    fg_rgb = _hex_to_rgb(fg_hex)

    img = Image.new("RGB", (hi, hi), bg_rgb)
    draw = ImageDraw.Draw(img)

    margin = scale
    draw.ellipse(
        [margin, margin, hi - margin, hi - margin],
        fill=ball_rgb,
    )

    if num > 0:
        label = str(num)
        font_size = max(12, int(hi * 0.35))
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", font_size)
        except (IOError, OSError):
            try:
                font = ImageFont.truetype("arial.ttf", font_size)
            except (IOError, OSError):
                font = ImageFont.load_default()

        bbox = draw.textbbox((0, 0), label, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = (hi - tw) // 2 - bbox[0]
        ty = (hi - th) // 2 - bbox[1]
        draw.text((tx, ty), label, fill=fg_rgb, font=font)

    img = img.resize((size, size), Image.LANCZOS)
    return ImageTk.PhotoImage(img)


class LottoBall(tk.Label):
    """PIL 슈퍼샘플링으로 렌더링한 부드러운 원형 로또 공 위젯.

    tk.Label에 PhotoImage를 붙여 표시한다.

    Attributes:
        num (int): 표시할 로또 번호.
        size (int): 공 지름(픽셀).
        parent_bg (str): 부모 프레임 배경색 HEX.
    """

    def __init__(
        self,
        parent: tk.Widget,
        num: int,
        size: int = config.BALL_SIZE_SMALL,
        parent_bg: str = config.UI_CARD_COLOR,
    ) -> None:
        """LottoBall 초기화.

        Args:
            parent (tk.Widget): 부모 위젯.
            num (int): 표시할 로또 번호 (0이면 빈 공).
            size (int): 공 지름(픽셀). 기본값 BALL_SIZE_SMALL.
            parent_bg (str): 부모 프레임 배경색 HEX. 배경 합성에 필요.
        """
        super().__init__(parent, bg=parent_bg, bd=0, highlightthickness=0)
        self.num = num
        self.size = size
        self.parent_bg = parent_bg
        self._photo: Optional[ImageTk.PhotoImage] = None
        self._draw(num)

    def _draw(self, num: int) -> None:
        """공 이미지를 렌더링하여 Label에 적용한다.

        Args:
            num (int): 그릴 번호.
        """
        self._photo = _render_ball_image(num, self.size, self.parent_bg)
        self.configure(image=self._photo, width=self.size, height=self.size)

    def update_num(self, num: int) -> None:
        """번호를 변경하고 다시 그린다.

        Args:
            num (int): 새 번호.
        """
        self.num = num
        self._draw(num)


# ---------------------------------------------------------------------------
# LottoApp 메인 윈도우
# ---------------------------------------------------------------------------


class LottoApp(ctk.CTk):
    """Lotto 번호 추천 GUI 앱 메인 윈도우.

    customtkinter CTk를 상속하여 Glass 다크 테마로 UI를 구성한다.

    Attributes:
        lotto (Optional[object]): 로드된 Lotto 클래스 인스턴스.
        _history (list[list[int]]): 최근 생성 번호 히스토리.
        _result_balls (list[LottoBall]): 결과 공 위젯 목록.
        _top_balls (list[LottoBall]): 가중치 상위 번호 공 위젯 목록.
        _history_rows (list[ctk.CTkFrame]): 히스토리 행 프레임 목록.
        _status_label (ctk.CTkLabel): 상태 바 레이블.
        _generate_btn (ctk.CTkButton): 번호 생성 버튼.
        _auto_btn (ctk.CTkButton): AUTO 버튼.
        _num_entry (ctk.CTkEntry): 번호 입력 Entry.
    """

    def __init__(self) -> None:
        """LottoApp 초기화."""
        super().__init__()

        ctk.set_appearance_mode(config.CTK_APPEARANCE)
        ctk.set_default_color_theme(config.CTK_COLOR_THEME)

        self.title(config.APP_TITLE)
        self.geometry(f"{config.APP_WIDTH}x{config.APP_HEIGHT}")
        self.resizable(False, False)
        self.configure(fg_color=config.UI_BG_COLOR)

        self.lotto: Optional[object] = None
        # _history 엔트리 형식: {"timestamp": "YYYY-MM-DD HH:MM:SS", "numbers": [int,...]}
        self._history: list[dict] = []
        self._result_balls: list[LottoBall] = []
        self._top_balls: list[LottoBall] = []
        self._history_rows: list[ctk.CTkFrame] = []

        # 위젯 참조 (타입 힌트용 사전 선언)
        self._status_label: Optional[ctk.CTkLabel] = None
        self._generate_btn: Optional[ctk.CTkButton] = None
        self._auto_btn: Optional[ctk.CTkButton] = None
        self._num_entry: Optional[ctk.CTkEntry] = None
        self._history_container: Optional[ctk.CTkFrame] = None
        # 바이어스 요약 위젯들 (v2.0.0 컬러 이모지 지원)
        self._moon_emoji_label: Optional[tk.Label] = None
        self._moon_text_label: Optional[ctk.CTkLabel] = None
        self._bias_sep1: Optional[ctk.CTkLabel] = None
        self._weather_emoji_label: Optional[tk.Label] = None
        self._weather_text_label: Optional[ctk.CTkLabel] = None
        self._bias_temp_label: Optional[ctk.CTkLabel] = None
        self._bias_emoji_size: int = 24
        self._bias_emoji_photos: dict = {}
        self._scroll_frame: Optional[ctk.CTkScrollableFrame] = None

        self._loading_msg: str = ""  # 콜백에서 설정한 최신 상태 메시지
        self._history_file: str = os.path.join(
            _get_runtime_dir(), "data", "lotto_history_log.csv"
        )

        self._build_ui()
        self._load_history()  # 이전 히스토리 복원
        # 콘텐츠 실제 크기에 맞춰 창 높이 자동 조정 (v2.1.1)
        # 카드 추가/제거에 따라 잘림 없이 모든 내용이 보이도록 한다.
        self.after(50, self._autofit_window)
        self._start_loading()

    # ------------------------------------------------------------------
    # UI 빌드
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        """전체 UI 섹션을 순서대로 빌드한다.

        창 크기가 작아져도 내용이 잘리지 않도록 상태바를 제외한 모든 카드를
        CTkScrollableFrame 안에 배치한다. 상태바는 하단에 고정.
        """
        # 상태바를 먼저 하단에 고정 (pack 순서상 scroll frame 보다 먼저 해야 함)
        self._build_status_bar()

        # 나머지 카드를 담을 스크롤 프레임
        self._scroll_frame = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color=config.UI_BTN_BG,
            scrollbar_button_hover_color=config.UI_BTN_HOVER,
        )
        self._scroll_frame.pack(fill="both", expand=True)

        self._build_header()
        self._build_bias_card()
        self._build_top_numbers_card()
        self._build_input_card()
        self._build_result_card()
        self._build_history_card()

    def _build_header(self) -> None:
        """헤더 섹션: 타이틀 + 버전 레이블."""
        header_frame = ctk.CTkFrame(self._scroll_frame, fg_color="transparent")
        header_frame.pack(
            fill="x", padx=config.CARD_PADX, pady=(16, config.SECTION_PADY)
        )

        title_label = ctk.CTkLabel(
            header_frame,
            text="🎰 Lotto 번호 추천기",
            font=(config.UI_FONT_FAMILY, config.UI_FONT_SIZE_TITLE, "bold"),
            text_color=config.UI_FG_COLOR,
        )
        title_label.pack(side="left")

        version_label = ctk.CTkLabel(
            header_frame,
            text=f"v{config.APP_VERSION}",
            font=(config.UI_FONT_FAMILY, config.UI_FONT_SIZE),
            text_color=config.UI_MUTED_FG,
        )
        version_label.pack(side="right", padx=(0, 4))

    def _build_bias_card(self) -> None:
        """오늘의 바이어스 카드: 달 위상 · 날씨 요약 + 이유 한 줄 (v2.0.0).

        데이터 로딩 전에는 중립 텍스트로 표시되고, 로딩 완료 후
        `_display_bias_info()` 에서 실제 값으로 갱신된다.
        이모지는 컬러 이모지 폰트로 PIL 이미지를 만들어 tk.Label 에 붙여
        tkinter 의 흑백 이모지 한계를 우회한다. 온도 텍스트에는 기온별
        그라디언트 색상을 입힌다.
        """
        card = ctk.CTkFrame(
            self._scroll_frame,
            fg_color=config.UI_CARD_COLOR,
            corner_radius=config.CARD_CORNER_RADIUS,
        )
        card.pack(fill="x", padx=config.CARD_PADX, pady=config.SECTION_PADY)

        label = ctk.CTkLabel(
            card,
            text="오늘의 테마",
            font=(config.UI_FONT_FAMILY, config.UI_FONT_SIZE),
            text_color=config.UI_SUB_FG_COLOR,
        )
        label.pack(anchor="w", padx=12, pady=(10, 2))

        # 요약 라인: [달 이모지 이미지] 상현 · [날씨 이모지 이미지] 맑음 · 10°C
        summary_row = ctk.CTkFrame(card, fg_color="transparent")
        summary_row.pack(anchor="w", padx=12, pady=(0, 2), fill="x")

        emoji_size = config.UI_FONT_SIZE_LARGE + 8  # 폰트보다 약간 크게

        self._moon_emoji_label = tk.Label(
            summary_row,
            bg=config.UI_CARD_COLOR,
            bd=0,
            highlightthickness=0,
        )
        self._moon_emoji_label.pack(side="left", padx=(0, 4))

        self._moon_text_label = ctk.CTkLabel(
            summary_row,
            text="테마 정보 수집 중...",
            font=(config.UI_FONT_FAMILY, config.UI_FONT_SIZE_LARGE, "bold"),
            text_color=config.UI_FG_COLOR,
        )
        self._moon_text_label.pack(side="left")

        self._bias_sep1 = ctk.CTkLabel(
            summary_row,
            text=" · ",
            font=(config.UI_FONT_FAMILY, config.UI_FONT_SIZE_LARGE, "bold"),
            text_color=config.UI_SUB_FG_COLOR,
        )
        self._bias_sep1.pack(side="left")
        self._bias_sep1.pack_forget()  # 데이터 로딩 전 숨김

        self._weather_emoji_label = tk.Label(
            summary_row,
            bg=config.UI_CARD_COLOR,
            bd=0,
            highlightthickness=0,
        )
        self._weather_emoji_label.pack(side="left", padx=(0, 4))
        self._weather_emoji_label.pack_forget()

        self._weather_text_label = ctk.CTkLabel(
            summary_row,
            text="",
            font=(config.UI_FONT_FAMILY, config.UI_FONT_SIZE_LARGE, "bold"),
            text_color=config.UI_FG_COLOR,
        )
        self._weather_text_label.pack(side="left")
        self._weather_text_label.pack_forget()

        self._bias_temp_label = ctk.CTkLabel(
            summary_row,
            text="",
            font=(config.UI_FONT_FAMILY, config.UI_FONT_SIZE_LARGE, "bold"),
            text_color=config.UI_FG_COLOR,
        )
        self._bias_temp_label.pack(side="left")

        # 추첨 모델 라인 — 실제 추첨에 적용되는 가중치 3축 비율 (v2.2.0)
        cfg = config.LottoConfig
        w_uni = int(getattr(cfg, "weight_uniform", 0.20) * 100)
        w_freq = int(getattr(cfg, "weight_frequency", 0.40) * 100)
        w_rec = int(getattr(cfg, "weight_recency", 0.40) * 100)
        model_text = (
            f"🎯 실제 추첨:  균등 {w_uni}%  ·  빈도 {w_freq}%  ·  " f"최근성 {w_rec}%"
        )
        self._bias_model_label = ctk.CTkLabel(
            card,
            text=model_text,
            font=(config.UI_FONT_FAMILY, config.UI_FONT_SIZE),
            text_color=config.UI_SUB_FG_COLOR,
            justify="left",
            wraplength=config.APP_WIDTH - 3 * config.CARD_PADX - 24,
        )
        self._bias_model_label.pack(anchor="w", padx=12, pady=(0, 10))

        self._bias_emoji_size = emoji_size
        self._bias_emoji_photos: dict[str, ImageTk.PhotoImage] = {}

    def _set_emoji_image(self, label: tk.Label, emoji: str, key: str) -> bool:
        """tk.Label 에 컬러 이모지 이미지를 설정한다.

        Args:
            label: 이모지를 넣을 Label 위젯.
            emoji: 렌더링할 이모지 문자.
            key: _bias_emoji_photos 에 저장할 키 (GC 방지용).

        Returns:
            bool: 렌더링 성공 여부. 실패 시 텍스트 fallback 필요.
        """
        if not emoji:
            label.configure(image="", text="")
            return True

        photo = _render_emoji_image(
            emoji=emoji,
            size=self._bias_emoji_size,
            parent_bg=config.UI_CARD_COLOR,
        )
        if photo is None:
            # 컬러 이모지 폰트가 없으면 그냥 텍스트로 표시 (흑백 fallback)
            label.configure(image="", text=emoji)
            return False

        self._bias_emoji_photos[key] = photo  # GC 방지용 보유
        label.configure(image=photo, text="")
        return True

    def _display_bias_info(self) -> None:
        """Lotto 인스턴스의 bias_info 로 바이어스 카드 텍스트를 갱신한다.

        이모지는 PIL 컬러 렌더링, 온도는 기온별 그라디언트 색상으로 처리.
        순서 보장을 위해 매번 모든 위젯을 pack_forget 한 뒤 올바른 순서로
        다시 pack 한다: [달🌓] 상현 · [날씨☀] 맑음 · 10°C
        """
        if not self._moon_text_label:
            return
        bias_info = getattr(self.lotto, "bias_info", None) if self.lotto else None

        # 1단계: 모든 요약 위젯을 일단 숨김
        for widget in (
            self._moon_emoji_label,
            self._moon_text_label,
            self._bias_sep1,
            self._weather_emoji_label,
            self._weather_text_label,
            self._bias_temp_label,
        ):
            if widget is not None:
                widget.pack_forget()

        # 바이어스 없음 / 비활성
        if bias_info is None or not getattr(bias_info, "summary", ""):
            self._moon_emoji_label.configure(image="", text="")
            self._moon_text_label.configure(
                text="테마 정보 없음", text_color=config.UI_FG_COLOR
            )
            self._moon_text_label.pack(side="left")
            return

        # 2단계: 좌→우 순서대로 다시 pack (이 순서가 화면 표시 순서)

        # (A) 달 이모지 + 위상 이름
        self._set_emoji_image(
            self._moon_emoji_label, bias_info.phase_icon or "", "moon"
        )
        self._moon_emoji_label.pack(side="left", padx=(0, 4))

        self._moon_text_label.configure(
            text=bias_info.phase_name or "",
            text_color=config.UI_FG_COLOR,
        )
        self._moon_text_label.pack(side="left")

        # (B) 날씨 이모지 + 이름 (있을 때만)
        if bias_info.weather_name:
            self._bias_sep1.pack(side="left")

            self._set_emoji_image(
                self._weather_emoji_label, bias_info.weather_icon or "", "weather"
            )
            self._weather_emoji_label.pack(side="left", padx=(0, 4))

            self._weather_text_label.configure(
                text=bias_info.weather_name,
                text_color=config.UI_FG_COLOR,
            )
            self._weather_text_label.pack(side="left")

        # (C) 온도 텍스트 (기온별 색상) — 항상 맨 오른쪽
        temp = bias_info.temperature
        if temp is not None:
            temp_color = _temperature_to_color(temp)
            self._bias_temp_label.configure(
                text=f" · {temp:.0f}°C",
                text_color=temp_color,
            )
            self._bias_temp_label.pack(side="left")

    def _build_top_numbers_card(self) -> None:
        """가중치 상위 번호 카드: 상위 10개 번호를 5+5 두 줄로 표시."""
        card = ctk.CTkFrame(
            self._scroll_frame,
            fg_color=config.UI_CARD_COLOR,
            corner_radius=config.CARD_CORNER_RADIUS,
        )
        card.pack(fill="x", padx=config.CARD_PADX, pady=config.SECTION_PADY)

        label = ctk.CTkLabel(
            card,
            text="가중치 상위 번호",
            font=(config.UI_FONT_FAMILY, config.UI_FONT_SIZE),
            text_color=config.UI_SUB_FG_COLOR,
        )
        label.pack(anchor="w", padx=12, pady=(10, 4))

        row1_frame = ctk.CTkFrame(card, fg_color="transparent")
        row1_frame.pack(pady=(2, 0))
        row2_frame = ctk.CTkFrame(card, fg_color="transparent")
        row2_frame.pack(pady=(4, 10))

        self._top_balls = []
        for i in range(10):
            frame = row1_frame if i < 5 else row2_frame
            ball = LottoBall(
                frame,
                num=0,
                size=config.BALL_SIZE_SMALL,
                parent_bg=config.UI_CARD_COLOR,
            )
            ball.pack(side="left", padx=4)
            self._top_balls.append(ball)

    def _build_input_card(self) -> None:
        """입력 카드: Entry + AUTO 버튼 + 생성 버튼."""
        card = ctk.CTkFrame(
            self._scroll_frame,
            fg_color=config.UI_CARD_COLOR,
            corner_radius=config.CARD_CORNER_RADIUS,
        )
        card.pack(fill="x", padx=config.CARD_PADX, pady=config.SECTION_PADY)

        hint_label = ctk.CTkLabel(
            card,
            text="번호 직접 입력 (공백으로 구분, 최대 6개)",
            font=(config.UI_FONT_FAMILY, config.UI_FONT_SIZE),
            text_color=config.UI_SUB_FG_COLOR,
        )
        hint_label.pack(anchor="w", padx=12, pady=(10, 4))

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(0, 12))

        self._num_entry = ctk.CTkEntry(
            row,
            placeholder_text="예: 3 7 14 29",
            fg_color=config.UI_CARD2_COLOR,
            border_color=config.UI_BORDER_COLOR,
            text_color=config.UI_FG_COLOR,
            placeholder_text_color=config.UI_MUTED_FG,
            corner_radius=config.CORNER_RADIUS,
            height=40,
        )
        self._num_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self._num_entry.bind("<Return>", lambda _e: self._generate())

        self._auto_btn = ctk.CTkButton(
            row,
            text="AUTO",
            width=64,
            height=40,
            fg_color=config.UI_BTN_BG,
            hover_color=config.UI_BTN_HOVER,
            text_color=config.UI_ACCENT_COLOR,
            corner_radius=config.CORNER_RADIUS,
            font=(config.UI_FONT_FAMILY, config.UI_FONT_SIZE, "bold"),
            command=self._auto_generate,
        )
        self._auto_btn.pack(side="left", padx=(0, 8))

        self._generate_btn = ctk.CTkButton(
            row,
            text="생성",
            width=64,
            height=40,
            fg_color=config.UI_ACCENT_COLOR,
            hover_color=config.UI_ACCENT_HOVER,
            text_color="#FFFFFF",
            corner_radius=config.CORNER_RADIUS,
            font=(config.UI_FONT_FAMILY, config.UI_FONT_SIZE, "bold"),
            command=self._generate,
        )
        self._generate_btn.pack(side="left")

    def _build_result_card(self) -> None:
        """결과 카드: 생성된 6개 번호를 큰 공으로 표시."""
        card = ctk.CTkFrame(
            self._scroll_frame,
            fg_color=config.UI_CARD_COLOR,
            corner_radius=config.CARD_CORNER_RADIUS,
        )
        card.pack(fill="x", padx=config.CARD_PADX, pady=config.SECTION_PADY)

        label = ctk.CTkLabel(
            card,
            text="추천 번호",
            font=(config.UI_FONT_FAMILY, config.UI_FONT_SIZE),
            text_color=config.UI_SUB_FG_COLOR,
        )
        label.pack(anchor="w", padx=12, pady=(10, 4))

        balls_frame = ctk.CTkFrame(card, fg_color="transparent")
        balls_frame.pack(pady=(2, 12))

        self._result_balls = []
        for _ in range(6):
            ball = LottoBall(
                balls_frame,
                num=0,
                size=config.BALL_SIZE_LARGE,
                parent_bg=config.UI_CARD_COLOR,
            )
            ball.pack(side="left", padx=6)
            self._result_balls.append(ball)

    def _build_history_card(self) -> None:
        """히스토리 카드: 최근 HISTORY_MAX개 결과를 행별로 표시."""
        card = ctk.CTkFrame(
            self._scroll_frame,
            fg_color=config.UI_CARD_COLOR,
            corner_radius=config.CARD_CORNER_RADIUS,
        )
        card.pack(fill="x", padx=config.CARD_PADX, pady=config.SECTION_PADY)

        label = ctk.CTkLabel(
            card,
            text="히스토리",
            font=(config.UI_FONT_FAMILY, config.UI_FONT_SIZE),
            text_color=config.UI_SUB_FG_COLOR,
        )
        label.pack(anchor="w", padx=12, pady=(10, 4))

        self._history_container = ctk.CTkFrame(card, fg_color="transparent")
        self._history_container.pack(fill="x", padx=12, pady=(0, 10))

    def _build_status_bar(self) -> None:
        """상태 바: 하단 텍스트 레이블."""
        self._status_label = ctk.CTkLabel(
            self,
            text="데이터 로딩 중...",
            font=(config.UI_FONT_FAMILY, config.UI_FONT_SIZE),
            text_color=config.UI_MUTED_FG,
        )
        self._status_label.pack(side="bottom", pady=(4, 10))

    # ------------------------------------------------------------------
    # 창 크기 자동 조정 (v2.1.1)
    # ------------------------------------------------------------------

    def _autofit_window(self) -> None:
        """모든 카드가 잘림 없이 들어오도록 창 높이를 콘텐츠에 맞춘다.

        스크롤 프레임 내부 자식들의 실제 높이를 합산하여 창 높이를 설정한다.
        화면 해상도 한계는 90% 로 제한하여 작업표시줄 가림을 방지한다.
        """
        try:
            self.update_idletasks()
            if self._scroll_frame is None:
                return

            # 스크롤 프레임 내부 콘텐츠 컨테이너의 자식 높이를 모두 합산
            inner = self._scroll_frame
            children = []
            try:
                children = list(inner.winfo_children())
                # CTkScrollableFrame 은 내부에 parent_frame 을 두므로 한 단계 더
                if len(children) == 1 and hasattr(inner, "_parent_frame"):
                    children = list(inner._parent_frame.winfo_children())
            except Exception:
                children = []

            content_height = 0
            for w in children:
                try:
                    content_height += w.winfo_reqheight()
                    info = w.pack_info() if hasattr(w, "pack_info") else {}
                    pady = info.get("pady", 0)
                    if isinstance(pady, tuple):
                        content_height += sum(int(p) for p in pady)
                    else:
                        content_height += int(pady) * 2
                except Exception:
                    pass

            status_h = self._status_label.winfo_reqheight() if self._status_label else 0
            chrome = 60  # 타이틀바 + 여유

            desired = content_height + status_h + chrome
            screen_h = self.winfo_screenheight()
            max_h = int(screen_h * 0.90)
            new_h = max(config.APP_HEIGHT, min(desired, max_h))

            self.geometry(f"{config.APP_WIDTH}x{new_h}")
        except Exception:
            # 안전 폴백: 측정 실패 시 기존 크기 유지
            pass

    # ------------------------------------------------------------------
    # 데이터 로딩
    # ------------------------------------------------------------------

    def _start_loading(self) -> None:
        """버튼을 비활성화하고 백그라운드 스레드로 데이터 로딩을 시작한다."""
        self._set_buttons_state("disabled")
        self._loading_dots = 0
        self._animate_loading()
        thread = threading.Thread(target=self._load_data, daemon=True)
        thread.start()

    def _animate_loading(self) -> None:
        """로딩 중 점 애니메이션을 300ms 간격으로 갱신한다.

        콜백에서 설정된 최신 상태 메시지 뒤에 점을 붙여 표시한다.
        """
        if self.lotto is not None:
            return  # 로딩 완료 시 중단
        dots = "." * (self._loading_dots % 4)
        base_msg = self._loading_msg if self._loading_msg else "데이터 로딩 중"
        self._status_label.configure(
            text=f"{base_msg}{dots}",
            text_color=config.UI_MUTED_FG,
        )
        self._loading_dots += 1
        self.after(300, self._animate_loading)

    def _update_status(self, text: str) -> None:
        """메인 스레드에서 상태 바 텍스트를 갱신한다 (스레드 안전).

        애니메이션 루프가 이 메시지를 기반으로 점(...)을 붙여 표시한다.

        Args:
            text (str): 표시할 상태 메시지.
        """
        self._loading_msg = text

    def _load_data(self) -> None:
        """백그라운드 스레드에서 Lotto 인스턴스 생성 및 데이터 로딩.

        완료 후 after()를 통해 메인 스레드에서 _on_data_loaded를 호출한다.
        """
        try:
            lotto_module = _load_lotto_module()
            lotto_cls = lotto_module.Lotto

            runtime_dir = _get_runtime_dir()

            # LottoConfig 경로를 exe 위치 기준으로 오버라이드 (__init__ 호출 전)
            # data/, logs/는 번들 임시폴더가 아닌 exe 옆에 위치해야 함
            config.LottoConfig.log_dir_path = os.path.join(runtime_dir, "logs")
            config.LottoConfig.data_dir_path = os.path.join(runtime_dir, "data")

            lotto_instance = lotto_cls(progress_callback=self._update_status)

            lotto_instance.load_and_update_data(progress_callback=self._update_status)

            self._update_status("가중치 계산 중...")

            lotto_instance.calculate_weights()

            self.after(0, lambda: self._on_data_loaded(lotto_instance))
        except Exception as exc:
            import traceback

            err_msg = traceback.format_exc()
            # exe 환경에서 콘솔이 없으므로 파일에 저장
            try:
                runtime_dir = _get_runtime_dir()
                log_path = os.path.join(runtime_dir, "error.log")
                with open(log_path, "w", encoding="utf-8") as f:
                    f.write(err_msg)
            except Exception:
                pass
            self.after(0, lambda m=str(exc): self._on_data_error(m))

    def _on_data_loaded(self, lotto_instance: object) -> None:
        """데이터 로딩 완료 후 메인 스레드에서 UI를 갱신한다.

        Args:
            lotto_instance (object): 초기화 완료된 Lotto 인스턴스.
        """
        self.lotto = lotto_instance
        rounds = len(self.lotto.historical_data)
        last_round = self.lotto.get_last_saved_round()
        self._status_label.configure(
            text=f"데이터 준비 완료 | 총 {rounds}회차 | 최신: {last_round}회차",
            text_color=config.UI_SUCCESS_COLOR,
        )
        self._display_top_numbers()
        self._display_bias_info()
        self._set_buttons_state("normal")
        # 바이어스/상위번호 카드 채워진 뒤 다시 한 번 창 높이 재조정
        self.after(50, self._autofit_window)

    def _on_data_error(self, msg: str) -> None:
        """데이터 로딩 실패 시 메인 스레드에서 오류를 표시한다.

        Args:
            msg (str): 오류 메시지.
        """
        # 애니메이션 중단용 더미 인스턴스
        self.lotto = object()
        self._status_label.configure(
            text=f"로딩 실패: {msg}",
            text_color=config.UI_DANGER_COLOR,
        )
        self._set_buttons_state("normal")

    # ------------------------------------------------------------------
    # 번호 표시
    # ------------------------------------------------------------------

    def _display_top_numbers(self) -> None:
        """가중치 상위 10개 번호를 공 위젯에 반영한다."""
        if (
            not self.lotto
            or not hasattr(self.lotto, "weights")
            or not self.lotto.weights
        ):
            return
        top10 = sorted(self.lotto.weights.items(), key=lambda x: x[1], reverse=True)[
            :10
        ]
        for idx, (num, _weight) in enumerate(top10):
            self._top_balls[idx].update_num(num)

    def _display_result(self, numbers: list[int]) -> None:
        """생성된 6개 번호를 결과 공 위젯에 반영한다.

        Args:
            numbers (list[int]): 정렬된 6개 번호.
        """
        for idx, num in enumerate(numbers):
            self._result_balls[idx].update_num(num)

    def _add_to_history(self, numbers: list[int]) -> None:
        """번호를 히스토리에 추가하고 UI 갱신 및 파일 저장을 수행한다.

        Args:
            numbers (list[int]): 추가할 6개 번호.
        """
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "numbers": list(numbers),
        }
        self._history.insert(0, entry)
        if len(self._history) > config.HISTORY_MAX:
            self._history = self._history[: config.HISTORY_MAX]
        self._save_history()
        self._refresh_history()

    def _save_history(self) -> None:
        """히스토리를 CSV 파일로 저장한다.

        형식: timestamp,num1,num2,num3,num4,num5,num6 (헤더 없음, 7컬럼).
        """
        try:
            import csv as _csv

            os.makedirs(os.path.dirname(self._history_file), exist_ok=True)
            with open(self._history_file, "w", newline="", encoding="utf-8") as f:
                writer = _csv.writer(f)
                for entry in self._history:
                    writer.writerow([entry["timestamp"], *entry["numbers"]])
        except Exception:
            pass

    def _load_history(self) -> None:
        """CSV 파일에서 히스토리를 복원하고 UI에 반영한다.

        신규 포맷(timestamp + 6개 번호) 과 구버전 포맷(번호 6개만) 모두 수용한다.
        구버전 행은 timestamp 필드를 빈 문자열로 표시한다.
        """
        try:
            import csv as _csv

            if not os.path.exists(self._history_file):
                return
            loaded: list[dict] = []
            with open(self._history_file, "r", encoding="utf-8") as f:
                reader = _csv.reader(f)
                for row in reader:
                    if not row:
                        continue
                    first = row[0].strip() if row else ""
                    if first.isdigit():
                        # 구버전: 숫자 6개만 있는 행
                        nums = [int(x) for x in row if x.strip().isdigit()]
                        if len(nums) == 6:
                            loaded.append({"timestamp": "", "numbers": nums})
                    else:
                        # 신버전: timestamp + 숫자 6개
                        nums = [int(x) for x in row[1:] if x.strip().isdigit()]
                        if len(nums) == 6:
                            loaded.append({"timestamp": first, "numbers": nums})
            self._history = loaded[: config.HISTORY_MAX]
            self._refresh_history()
        except Exception:
            pass

    def _refresh_history(self) -> None:
        """히스토리 컨테이너를 현재 _history 목록으로 다시 그린다.

        각 행은 좌측에 생성 일시(2줄: 날짜/시각), 우측에 번호 공 6개로 배치한다.
        """
        if self._history_container is None:
            return

        for widget in self._history_container.winfo_children():
            widget.destroy()
        self._history_rows = []

        for entry in self._history:
            row_frame = ctk.CTkFrame(
                self._history_container,
                fg_color=config.UI_CARD2_COLOR,
                corner_radius=8,
            )
            row_frame.pack(fill="x", pady=3)
            self._history_rows.append(row_frame)

            ts = entry.get("timestamp", "")
            if ts and " " in ts:
                date_part, time_part = ts.split(" ", 1)
            else:
                date_part, time_part = ts, ""

            time_label = ctk.CTkLabel(
                row_frame,
                text=f"{date_part}\n{time_part}" if date_part else "—",
                font=(config.UI_FONT_FAMILY, config.UI_FONT_SIZE - 1),
                text_color=config.UI_SUB_FG_COLOR,
                justify="left",
                width=95,
                anchor="w",
            )
            time_label.pack(side="left", padx=(10, 6), pady=4)

            balls_inner = ctk.CTkFrame(row_frame, fg_color="transparent")
            balls_inner.pack(side="left", padx=(0, 8), pady=4)

            for num in entry["numbers"]:
                ball = LottoBall(
                    balls_inner,
                    num=num,
                    size=config.BALL_SIZE_HISTORY,
                    parent_bg=config.UI_CARD2_COLOR,
                )
                ball.pack(side="left", padx=3)

    # ------------------------------------------------------------------
    # 번호 생성
    # ------------------------------------------------------------------

    def _generate(self) -> None:
        """입력 Entry의 번호를 파싱하여 번호를 생성한다."""
        if not self.lotto or not hasattr(self.lotto, "lotto_num_generator"):
            return
        raw = self._num_entry.get().strip() if self._num_entry else ""
        num_list: list[int] = []

        if raw:
            seen: set[int] = set()
            tokens = raw.split()
            for token in tokens:
                try:
                    val = int(token)
                    if val not in seen:
                        seen.add(val)
                        num_list.append(val)
                except ValueError:
                    pass
            if len(num_list) > 6:
                self._status_label.configure(
                    text="번호는 최대 6개까지 입력 가능합니다.",
                    text_color=config.UI_DANGER_COLOR,
                )
                return

        try:
            result = self.lotto.lotto_num_generator(num_list)
        except Exception as exc:
            self._status_label.configure(
                text=f"생성 오류: {exc}",
                text_color=config.UI_DANGER_COLOR,
            )
            return

        self._display_result(result)
        self._add_to_history(result)
        self._status_label.configure(
            text=f"번호 생성 완료: {result}",
            text_color=config.UI_FG_COLOR,
        )

    def _auto_generate(self) -> None:
        """Entry를 비우고 완전 자동으로 번호를 생성한다."""
        if self._num_entry:
            self._num_entry.delete(0, "end")
        self._generate()

    # ------------------------------------------------------------------
    # 상태 관리
    # ------------------------------------------------------------------

    def _set_buttons_state(self, state: str) -> None:
        """생성 버튼과 AUTO 버튼의 활성/비활성 상태를 설정한다.

        Args:
            state (str): "normal" 또는 "disabled".
        """
        if self._generate_btn:
            self._generate_btn.configure(state=state)
        if self._auto_btn:
            self._auto_btn.configure(state=state)

    def bring_to_front(self) -> None:
        """최소화되거나 다른 창에 가려진 앱 창을 화면 맨 앞으로 올린다.

        반드시 메인(GUI) 스레드에서 호출해야 한다
        (다른 스레드에서는 ``self.after(0, app.bring_to_front)`` 사용).
        """
        self.deiconify()
        self.lift()
        # Windows 에서 lift 만으로는 앞으로 오지 않는 경우가 있어
        # topmost 를 잠깐 켰다가 끄는 방식으로 강제한다.
        self.attributes("-topmost", True)
        self.after(200, lambda: self.attributes("-topmost", False))
        self.focus_force()


# ---------------------------------------------------------------------------
# 진입점
# ---------------------------------------------------------------------------


def main() -> None:
    """앱을 실행한다.

    이미 실행 중인 인스턴스가 있으면 그 창을 앞으로 올리고
    새 창을 띄우지 않은 채 종료한다.
    """
    guard = SingleInstanceGuard(config.SINGLE_INSTANCE_PORT)
    if not guard.acquire():
        # 기존 인스턴스가 SHOW 신호를 받아 창을 앞으로 올린다.
        return
    app = LottoApp()
    guard.start_listener(lambda: app.after(0, app.bring_to_front))
    try:
        app.mainloop()
    finally:
        guard.release()


if __name__ == "__main__":
    main()
