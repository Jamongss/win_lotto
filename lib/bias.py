#!/usr/bin/python
# -*- coding:utf-8 -*-

"""달 위상 · 주간 날씨 기반 "오늘의 테마" 모듈.

v2.1.0 부터 이 모듈은 **표시 전용**이다. 실제 번호 추첨 가중치에는 영향을
주지 않으며, GUI/CLI 상단의 "오늘의 테마" 카드에 인포메이션으로만 노출된다.
multipliers 산출 로직은 향후 옵션을 다시 켤 때를 대비해 그대로 유지하지만,
호출 측(`Lotto._collect_bias_info`)에서 self.weights 에 곱하지 않는다.

수집 항목:

1. 달 위상 (phase): 신월→상현→보름→하현. 천문학 공식으로 오프라인 계산.
2. 주간 날씨 (weather): 서울 기준 Open-Meteo 공개 API (키 불필요).

외부 API 실패·타임아웃·오프라인 시 중립(폴백) 값을 반환한다.

Example:
    >>> info = get_bias(cache_path='/tmp/bias.json', timeout=3)
    >>> info.summary              # "🌕 보름 · ☁ 흐림 · 12°C"
    >>> info.reason_lines         # ["🌕 보름에 가까운 밤 — 짝수의 날", ...]
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta, timezone
from typing import Optional


# ---------------------------------------------------------------------------
# 데이터 구조
# ---------------------------------------------------------------------------


@dataclass
class BiasInfo:
    """바이어스 산출 결과.

    Attributes:
        multipliers (dict[int, float]): 번호 1~45 의 바이어스 계수.
            1.0 이면 영향 없음, 0.97~1.03 범위로 제한.
        phase_name (str): 달 위상 한국어 이름 (예: "보름").
        phase_icon (str): 달 위상 이모지.
        phase_value (float): 0.0(신월)~1.0(보름) 사이 값.
        weather_name (str): 날씨 한국어 이름 (예: "흐림").
        weather_icon (str): 날씨 이모지.
        temperature (Optional[float]): 섭씨 기온. 조회 실패 시 None.
        summary (str): "🌕 보름 · ☁ 흐림 · 12°C" 형식의 한줄 요약.
        reason_lines (list[str]): 어떤 번호가 어떤 이유로 부스트됐는지 설명.
        source (str): "live" (API 조회 성공) / "cache" / "fallback".
    """

    multipliers: dict[int, float] = field(default_factory=dict)
    phase_name: str = ""
    phase_icon: str = ""
    phase_value: float = 0.0
    weather_name: str = ""
    weather_icon: str = ""
    temperature: Optional[float] = None
    summary: str = ""
    reason_lines: list[str] = field(default_factory=list)
    source: str = "fallback"


# ---------------------------------------------------------------------------
# 달 위상 계산 (오프라인)
# ---------------------------------------------------------------------------


def compute_moon_phase(now: Optional[datetime] = None) -> tuple[float, str, str]:
    """주어진 시각의 달 위상을 계산한다.

    기준: 2000-01-06 18:14 UTC (신월), 삭망월 = 29.53058867 일.

    Args:
        now (datetime | None): 기준 시각 (None 이면 UTC now).

    Returns:
        tuple[float, str, str]:
            - phase (0.0~1.0): 0.0 신월, 0.25 상현, 0.5 보름, 0.75 하현
            - name (str): 한국어 이름 ("신월"/"초승달"/"상현"/"차는 달"/
                          "보름"/"지는 달"/"하현"/"그믐달")
            - icon (str): 이모지 ("🌑"/"🌒"/"🌓"/"🌔"/"🌕"/"🌖"/"🌗"/"🌘")
    """
    if now is None:
        now = datetime.now(timezone.utc)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)

    reference = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)
    synodic_month = 29.53058867

    delta_days = (now - reference).total_seconds() / 86400.0
    phase = (delta_days % synodic_month) / synodic_month  # 0.0~1.0

    slots: list[tuple[str, str]] = [
        ("신월", "🌑"),
        ("초승달", "🌒"),
        ("상현", "🌓"),
        ("차는 달", "🌔"),
        ("보름", "🌕"),
        ("지는 달", "🌖"),
        ("하현", "🌗"),
        ("그믐달", "🌘"),
    ]
    idx = int(phase * 8 + 0.5) % 8
    name, icon = slots[idx]
    return phase, name, icon


# ---------------------------------------------------------------------------
# 날씨 조회 (Open-Meteo — 키 불필요, 무료)
# ---------------------------------------------------------------------------

# 서울 좌표 (필요시 config 에서 오버라이드 가능)
DEFAULT_LAT = 37.5665
DEFAULT_LON = 126.9780


def fetch_weather(
    lat: float = DEFAULT_LAT,
    lon: float = DEFAULT_LON,
    timeout: float = 3.0,
) -> Optional[dict]:
    """Open-Meteo 에서 현재 기상 정보를 조회한다.

    Args:
        lat (float): 위도.
        lon (float): 경도.
        timeout (float): 요청 타임아웃 (초).

    Returns:
        dict | None: {"temperature": float, "weathercode": int} 혹은 None(실패).
            weathercode 는 WMO 표준 코드 (0=맑음, 3=흐림, 61+=비, 71+=눈 등).
    """
    try:
        import requests

        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": lat,
            "longitude": lon,
            "current_weather": "true",
            "timezone": "auto",
        }
        response = requests.get(url, params=params, timeout=timeout)
        if response.status_code != 200:
            return None
        data = response.json()
        cw = data.get("current_weather") or {}
        if "temperature" not in cw or "weathercode" not in cw:
            return None
        return {
            "temperature": float(cw["temperature"]),
            "weathercode": int(cw["weathercode"]),
        }
    except Exception:
        return None


def classify_weather(code: int) -> tuple[str, str, str]:
    """WMO weathercode 를 한국어 라벨·이모지·카테고리로 분류한다.

    Args:
        code (int): Open-Meteo weathercode.

    Returns:
        tuple[str, str, str]:
            - name (str): 한국어 이름
            - icon (str): 이모지
            - category (str): "clear" / "cloudy" / "rain" / "snow" / "unknown"
    """
    if code == 0:
        return "맑음", "☀", "clear"
    if code in (1, 2):
        return "대체로 맑음", "🌤", "clear"
    if code == 3:
        return "흐림", "☁", "cloudy"
    if code in (45, 48):
        return "안개", "🌫", "cloudy"
    if 51 <= code <= 67:
        return "비", "🌧", "rain"
    if 71 <= code <= 77:
        return "눈", "❄", "snow"
    if 80 <= code <= 82:
        return "소나기", "🌦", "rain"
    if 85 <= code <= 86:
        return "눈 소나기", "🌨", "snow"
    if 95 <= code <= 99:
        return "천둥번개", "⛈", "rain"
    return "알 수 없음", "🌡", "unknown"


# ---------------------------------------------------------------------------
# 바이어스 산출
# ---------------------------------------------------------------------------

# 바이어스 상한 — 가중치가 극단적으로 왜곡되지 않도록 ±3% 로 제한
BIAS_MIN = 0.97
BIAS_MAX = 1.03
BOOST = 1.03
DAMPEN = 0.985  # 반대쪽은 미세하게만 낮춤


def _small_primes_in_range() -> set[int]:
    """1~45 범위의 소수 집합을 반환한다."""
    return {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43}


def apply_moon_bias(
    multipliers: dict[int, float],
    phase_value: float,
    reason_lines: list[str],
) -> None:
    """달 위상에 따라 multipliers 를 in-place 수정한다.

    Args:
        multipliers (dict[int, float]): 수정할 계수 맵.
        phase_value (float): 0.0~1.0 위상값.
        reason_lines (list[str]): 이유 설명이 append 되는 리스트.
    """
    dist_full = abs(phase_value - 0.5)
    dist_new = min(phase_value, 1.0 - phase_value)
    dist_q = min(abs(phase_value - 0.25), abs(phase_value - 0.75))

    # v2.1.1: reason_lines 출력은 제거 (multipliers 계산은 유지 — 추후 옵션 부활 대비)
    if dist_full < 0.08:
        for num in range(1, 46):
            multipliers[num] *= BOOST if num % 2 == 0 else DAMPEN
    elif dist_new < 0.08:
        for num in range(1, 46):
            multipliers[num] *= BOOST if num % 2 == 1 else DAMPEN
    elif dist_q < 0.08:
        primes = _small_primes_in_range()
        for num in range(1, 46):
            multipliers[num] *= BOOST if num in primes else DAMPEN


def apply_weather_bias(
    multipliers: dict[int, float],
    category: str,
    temperature: Optional[float],
    reason_lines: list[str],
) -> None:
    """날씨에 따라 multipliers 를 in-place 수정한다.

    Args:
        multipliers (dict[int, float]): 수정할 계수 맵.
        category (str): classify_weather() 가 반환한 카테고리.
        temperature (float | None): 섭씨 기온.
        reason_lines (list[str]): 이유 설명이 append 되는 리스트.
    """
    # v2.1.1: reason_lines 출력은 제거 (multipliers 계산은 유지)
    if category in ("rain", "snow"):
        for num in range(1, 16):
            multipliers[num] *= BOOST
    elif category == "clear":
        for num in range(16, 31):
            multipliers[num] *= BOOST
    elif category == "cloudy":
        for num in range(31, 46):
            multipliers[num] *= BOOST

    if temperature is not None:
        if temperature <= -5.0:
            multipliers[1] *= BOOST
            multipliers[2] *= BOOST
        elif temperature >= 30.0:
            multipliers[44] *= BOOST
            multipliers[45] *= BOOST


def _clamp_multipliers(multipliers: dict[int, float]) -> None:
    """모든 번호의 바이어스 계수를 [BIAS_MIN, BIAS_MAX] 범위로 클램프한다."""
    for num, value in multipliers.items():
        if value < BIAS_MIN:
            multipliers[num] = BIAS_MIN
        elif value > BIAS_MAX:
            multipliers[num] = BIAS_MAX


# ---------------------------------------------------------------------------
# 캐시 (하루 1회만 API 호출)
# ---------------------------------------------------------------------------


CACHE_VERSION = 2  # v2.1.1: reason_lines 제거. 옛 캐시(v1)는 자동 무시


def _load_cache(cache_path: Optional[str]) -> Optional[dict]:
    """캐시 파일을 읽어 오늘자 + 호환 버전이면 반환한다.

    Args:
        cache_path (str | None): 캐시 파일 경로. None 이면 캐시 미사용.

    Returns:
        dict | None: 캐시된 BiasInfo 직렬화 dict. 없거나 만료/구버전이면 None.
    """
    if not cache_path or not os.path.exists(cache_path):
        return None
    try:
        with open(cache_path, "r", encoding="utf-8") as f:
            cached = json.load(f)
        saved_date = cached.get("_cache_date", "")
        today = datetime.now().strftime("%Y-%m-%d")
        if saved_date != today:
            return None
        if int(cached.get("_cache_version", 1)) < CACHE_VERSION:
            return None
        return cached
    except (IOError, OSError, ValueError):
        return None


def _save_cache(cache_path: Optional[str], info: BiasInfo) -> None:
    """BiasInfo 를 JSON 으로 저장한다. 실패는 조용히 무시한다.

    Args:
        cache_path (str | None): 저장 경로. None 이면 스킵.
        info (BiasInfo): 저장할 바이어스 정보.
    """
    if not cache_path:
        return
    try:
        payload = asdict(info)
        payload["_cache_date"] = datetime.now().strftime("%Y-%m-%d")
        payload["_cache_version"] = CACHE_VERSION
        # JSON 키는 문자열이어야 하므로 int → str 변환
        payload["multipliers"] = {str(k): v for k, v in info.multipliers.items()}
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    except (IOError, OSError, TypeError):
        pass


def _info_from_cache(cached: dict) -> BiasInfo:
    """캐시 dict 를 BiasInfo 로 복원한다. v2.1.1: reason_lines 는 항상 빈 리스트."""
    multipliers = {int(k): float(v) for k, v in cached.get("multipliers", {}).items()}
    return BiasInfo(
        multipliers=multipliers,
        phase_name=cached.get("phase_name", ""),
        phase_icon=cached.get("phase_icon", ""),
        phase_value=float(cached.get("phase_value", 0.0)),
        weather_name=cached.get("weather_name", ""),
        weather_icon=cached.get("weather_icon", ""),
        temperature=cached.get("temperature"),
        summary=cached.get("summary", ""),
        reason_lines=[],
        source="cache",
    )


# ---------------------------------------------------------------------------
# 공개 API
# ---------------------------------------------------------------------------


def _build_fallback(reason: str = "") -> BiasInfo:
    """외부 조회 실패 시 영향 없는 중립 바이어스를 반환한다.

    Args:
        reason (str): 폴백 사유 (로그/UI 설명용).

    Returns:
        BiasInfo: 모든 계수가 1.0 인 중립 정보.
    """
    multipliers = {num: 1.0 for num in range(1, 46)}
    return BiasInfo(
        multipliers=multipliers,
        phase_name="",
        phase_icon="",
        phase_value=0.0,
        weather_name="",
        weather_icon="",
        temperature=None,
        summary="오늘의 테마 정보 없음 (오프라인 또는 비활성)",
        reason_lines=[reason] if reason else [],
        source="fallback",
    )


def get_bias(
    cache_path: Optional[str] = None,
    timeout: float = 3.0,
    lat: float = DEFAULT_LAT,
    lon: float = DEFAULT_LON,
    use_weather: bool = True,
    use_moon: bool = True,
    now: Optional[datetime] = None,
) -> BiasInfo:
    """오늘자 달 위상·날씨 기반 바이어스 정보를 반환한다.

    Args:
        cache_path (str | None): 캐시 파일 경로 (JSON). 있으면 하루 1회만 API 호출.
        timeout (float): 날씨 API 타임아웃.
        lat (float): 위도.
        lon (float): 경도.
        use_weather (bool): False 면 날씨 바이어스 생략.
        use_moon (bool): False 면 달 바이어스 생략.
        now (datetime | None): 기준 시각 (테스트용). None 이면 현재.

    Returns:
        BiasInfo: 바이어스 정보. 모든 API 실패 시 중립값으로 폴백.
    """
    cached = _load_cache(cache_path) if cache_path else None
    if cached is not None:
        return _info_from_cache(cached)

    multipliers = {num: 1.0 for num in range(1, 46)}
    reason_lines: list[str] = []
    phase_name = phase_icon = ""
    phase_value = 0.0
    weather_name = weather_icon = ""
    temperature: Optional[float] = None
    had_any_signal = False

    if use_moon:
        phase_value, phase_name, phase_icon = compute_moon_phase(now)
        apply_moon_bias(multipliers, phase_value, reason_lines)
        had_any_signal = True

    if use_weather:
        weather = fetch_weather(lat=lat, lon=lon, timeout=timeout)
        if weather is not None:
            temperature = weather["temperature"]
            weather_name, weather_icon, category = classify_weather(weather["weathercode"])
            apply_weather_bias(multipliers, category, temperature, reason_lines)
            had_any_signal = True

    if not had_any_signal:
        return _build_fallback("바이어스 비활성")

    _clamp_multipliers(multipliers)

    summary_parts: list[str] = []
    if phase_icon:
        summary_parts.append(f"{phase_icon} {phase_name}")
    if weather_icon:
        summary_parts.append(f"{weather_icon} {weather_name}")
    if temperature is not None:
        summary_parts.append(f"{temperature:.0f}°C")
    summary = " · ".join(summary_parts) if summary_parts else "오늘의 테마 정보 없음"

    info = BiasInfo(
        multipliers=multipliers,
        phase_name=phase_name,
        phase_icon=phase_icon,
        phase_value=phase_value,
        weather_name=weather_name,
        weather_icon=weather_icon,
        temperature=temperature,
        summary=summary,
        reason_lines=reason_lines,
        source="live",
    )

    if cache_path:
        _save_cache(cache_path, info)

    return info
