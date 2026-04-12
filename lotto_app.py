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
from typing import Optional

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont, ImageTk

from cfg import config

__author__ = "Jamong"
__version__ = "1.0.0"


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
        self._history: list[list[int]] = []
        self._result_balls: list[LottoBall] = []
        self._top_balls: list[LottoBall] = []
        self._history_rows: list[ctk.CTkFrame] = []

        # 위젯 참조 (타입 힌트용 사전 선언)
        self._status_label: Optional[ctk.CTkLabel] = None
        self._generate_btn: Optional[ctk.CTkButton] = None
        self._auto_btn: Optional[ctk.CTkButton] = None
        self._num_entry: Optional[ctk.CTkEntry] = None
        self._history_container: Optional[ctk.CTkFrame] = None

        self._loading_msg: str = ""  # 콜백에서 설정한 최신 상태 메시지
        self._history_file: str = os.path.join(_get_runtime_dir(), "data", "lotto_history_log.csv")

        self._build_ui()
        self._load_history()  # 이전 히스토리 복원
        self._start_loading()

    # ------------------------------------------------------------------
    # UI 빌드
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        """전체 UI 섹션을 순서대로 빌드한다."""
        self._build_header()
        self._build_top_numbers_card()
        self._build_input_card()
        self._build_result_card()
        self._build_history_card()
        self._build_status_bar()

    def _build_header(self) -> None:
        """헤더 섹션: 타이틀 + 버전 레이블."""
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", padx=config.CARD_PADX, pady=(16, config.SECTION_PADY))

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

    def _build_top_numbers_card(self) -> None:
        """가중치 상위 번호 카드: 상위 10개 번호를 5+5 두 줄로 표시."""
        card = ctk.CTkFrame(
            self,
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
            self,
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
            self,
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
            self,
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
        self._set_buttons_state("normal")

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
        if not self.lotto or not hasattr(self.lotto, "weights") or not self.lotto.weights:
            return
        top10 = sorted(
            self.lotto.weights.items(), key=lambda x: x[1], reverse=True
        )[:10]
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
        self._history.insert(0, list(numbers))
        if len(self._history) > config.HISTORY_MAX:
            self._history = self._history[: config.HISTORY_MAX]
        self._save_history()
        self._refresh_history()

    def _save_history(self) -> None:
        """히스토리를 CSV 파일로 저장한다."""
        try:
            import csv as _csv
            os.makedirs(os.path.dirname(self._history_file), exist_ok=True)
            with open(self._history_file, "w", newline="", encoding="utf-8") as f:
                writer = _csv.writer(f)
                for row in self._history:
                    writer.writerow(row)
        except Exception:
            pass

    def _load_history(self) -> None:
        """CSV 파일에서 히스토리를 복원하고 UI에 반영한다."""
        try:
            import csv as _csv
            if not os.path.exists(self._history_file):
                return
            with open(self._history_file, "r", encoding="utf-8") as f:
                reader = _csv.reader(f)
                loaded = []
                for row in reader:
                    nums = [int(x) for x in row if x.strip().isdigit()]
                    if len(nums) == 6:
                        loaded.append(nums)
            self._history = loaded[: config.HISTORY_MAX]
            self._refresh_history()
        except Exception:
            pass

    def _refresh_history(self) -> None:
        """히스토리 컨테이너를 현재 _history 목록으로 다시 그린다."""
        if self._history_container is None:
            return

        for widget in self._history_container.winfo_children():
            widget.destroy()
        self._history_rows = []

        for row_nums in self._history:
            row_frame = ctk.CTkFrame(
                self._history_container,
                fg_color=config.UI_CARD2_COLOR,
                corner_radius=8,
            )
            row_frame.pack(fill="x", pady=3)
            self._history_rows.append(row_frame)

            balls_inner = ctk.CTkFrame(row_frame, fg_color="transparent")
            balls_inner.pack(padx=8, pady=4)

            for num in row_nums:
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


# ---------------------------------------------------------------------------
# 진입점
# ---------------------------------------------------------------------------


def main() -> None:
    """앱을 실행한다."""
    app = LottoApp()
    app.mainloop()


if __name__ == "__main__":
    main()
