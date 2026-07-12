#!/usr/bin/python
# -*- coding:utf-8 -*-

"""Lotto 프로그램 설정 모듈."""


class LottoConfig:
    """Lotto 프로그램 설정 클래스.

    Attributes:
        logger_name (str): 로거 이름.
        log_dir_path (str): 로그 파일 저장 디렉토리 경로.
        log_file_name (str): 로그 파일 이름.
        backup_count (int): 로그 파일 최대 백업 개수.
        log_level (str): 로그 레벨 ('debug', 'info', 'warning', 'error', 'critical').
        use_all_rounds (bool): True이면 전체 역대 데이터, False이면 최근 데이터만 사용.
        recent_rounds (int): use_all_rounds가 False일 때 수집할 회차 수.
        api_timeout (int): API 요청 타임아웃(초).
        data_dir_path (str): 데이터 저장 디렉토리 경로.
        data_file_name (str): 역대 당첨번호 CSV 파일명.
    """

    logger_name: str = "Lotto"
    log_dir_path: str = "logs"
    log_file_name: str = "lotto_number.log"
    backup_count: int = 5
    log_level: str = "info"

    # API 설정
    use_all_rounds: bool = True  # True: 전체 역대 데이터, False: 최근 데이터만
    recent_rounds: int = 100  # use_all_rounds가 False일 때 수집할 회차 수
    api_timeout: int = 10  # API 요청 타임아웃 (초) - 홈페이지 개편 후 응답 느림

    # 데이터 캐싱 설정
    data_dir_path: str = "data"  # 데이터 저장 디렉토리
    data_file_name: str = "lotto_history.csv"  # 역대 당첨번호 CSV 파일명

    # 바이어스 설정 (v2.0.0~) - 달 위상 · 날씨 인포메이션
    # v2.1.0 부터는 가중치 곱셈에서 분리되어 GUI/CLI 표시 전용으로만 사용된다.
    bias_enabled: bool = True  # 바이어스 정보 수집 on/off (표시용)
    bias_use_moon: bool = True
    bias_use_weather: bool = True
    bias_api_timeout: float = 3.0
    bias_cache_file_name: str = "bias_cache.json"
    bias_latitude: float = 37.5665
    bias_longitude: float = 126.9780

    # 가중치 3축 비율 (v2.2.0) - 합 = 1.0
    # v2.1.x 의 콜드 보정(최근 N 회차 미출현 번호 부스트)은 도박사의 오류이며
    # 적중률에 효과가 없음이 백테스트로 확인되어 v2.2.0 에서 제거되었다.
    weight_uniform: float = 0.20  # 균등 베이스
    weight_frequency: float = 0.40  # 전체 출현 빈도
    weight_recency: float = 0.40  # 최근 회차 가중치


# --- GUI 앱 설정 ---
APP_TITLE: str = "Lotto 번호 추천기"
APP_VERSION: str = "2.2.1"
APP_WIDTH: int = 540  # 스크롤바 공간 포함
APP_HEIGHT: int = 980  # 초기 폴백 높이 — 실제 표시는 _autofit_window 가 콘텐츠에 맞춤
SINGLE_INSTANCE_PORT: int = 47645  # 중복 실행 방지용 localhost 잠금 포트

# --- customtkinter 테마 ---
CTK_APPEARANCE: str = "dark"
CTK_COLOR_THEME: str = "blue"

# --- 폰트 ---
UI_FONT_FAMILY: str = "Segoe UI Variable"
UI_FONT_FAMILY_FALLBACK: str = "Segoe UI"
UI_FONT_SIZE: int = 13
UI_FONT_SIZE_LARGE: int = 16
UI_FONT_SIZE_TITLE: int = 22

# --- Glass 다크 팔레트 ---
UI_BG_COLOR: str = "#0D1117"
UI_CARD_COLOR: str = "#161B22"
UI_CARD2_COLOR: str = "#1F2937"
UI_FG_COLOR: str = "#F0F6FC"
UI_SUB_FG_COLOR: str = "#8B949E"
UI_MUTED_FG: str = "#484F58"
UI_ACCENT_COLOR: str = "#58A6FF"
UI_ACCENT_HOVER: str = "#79B8FF"
UI_BTN_BG: str = "#21262D"
UI_BTN_HOVER: str = "#30363D"
UI_BTN_FG: str = "#C9D1D9"
UI_BORDER_COLOR: str = "#30363D"
UI_SUCCESS_COLOR: str = "#3FB950"
UI_DANGER_COLOR: str = "#F85149"

# --- 로또 공 색상 (실제 로또와 동일) ---
BALL_COLORS: dict = {
    "orange": {"range": (1, 10), "bg": "#FF8C00", "fg": "#FFFFFF"},
    "blue": {"range": (11, 20), "bg": "#1565C0", "fg": "#FFFFFF"},
    "red": {"range": (21, 30), "bg": "#C62828", "fg": "#FFFFFF"},
    "gray": {"range": (31, 40), "bg": "#9E9E9E", "fg": "#000000"},
    "green": {"range": (41, 45), "bg": "#2E7D32", "fg": "#FFFFFF"},
}

# --- 온도 색상 스톱 (v2.0.0) — 섭씨 기온별 텍스트 색상 (선형 보간) ---
# 차가움(파랑) → 뜨거움(빨강) 으로 자연스럽게 그라디언트. 다크 배경 위에서 잘 보이도록
# 밝은 톤으로 조정한 값들을 사용한다.
TEMP_COLOR_STOPS: list = [
    (-20.0, "#7BB3FF"),  # 극한 한파 - 밝은 하늘파랑
    (-5.0, "#5DADFF"),  # 한파 - 시원한 파랑
    (5.0, "#5ED3F4"),  # 쌀쌀 - 옅은 청록
    (15.0, "#6EE7A1"),  # 선선 - 연녹색
    (22.0, "#F5D76E"),  # 쾌적~온화 - 밝은 노랑
    (30.0, "#FFA94D"),  # 더움 - 주황
    (38.0, "#FF6B5B"),  # 폭염 - 진한 산호빛 빨강
]

# --- 레이아웃 치수 ---
CORNER_RADIUS: int = 16
CARD_CORNER_RADIUS: int = 12
BALL_SIZE_SMALL: int = 40  # 가중치 상위 번호 공 지름
BALL_SIZE_LARGE: int = 56  # 결과 공 지름
BALL_SIZE_HISTORY: int = 36  # 히스토리 공 지름
CARD_PADX: int = 16
SECTION_PADY: int = 6
HISTORY_MAX: int = 5
