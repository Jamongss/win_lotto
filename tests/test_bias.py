"""lib/bias.py 단위 테스트 (v2.0.0).

외부 API 호출 없이 달 위상 계산·분류·클램프·폴백 동작을 검증한다.
"""

import json
import os
from datetime import datetime, timezone

import pytest

from lib import bias


class TestComputeMoonPhase:
    """달 위상 계산 검증."""

    def test_returns_phase_name_icon(self) -> None:
        """phase 값·이름·이모지 3튜플을 반환하는지 확인한다."""
        phase, name, icon = bias.compute_moon_phase(datetime(2026, 4, 24))
        assert 0.0 <= phase <= 1.0
        assert isinstance(name, str) and len(name) > 0
        assert isinstance(icon, str) and len(icon) > 0

    def test_phase_is_cyclic(self) -> None:
        """약 29.53 일 주기로 같은 위상이 반복되는지 확인한다."""
        t0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
        t1 = datetime(2026, 1, 1 + 29, tzinfo=timezone.utc)  # 약 1 삭망월
        p0, _, _ = bias.compute_moon_phase(t0)
        p1, _, _ = bias.compute_moon_phase(t1)
        diff = min(abs(p0 - p1), 1.0 - abs(p0 - p1))
        assert diff < 0.05, f"주기성 위반: {p0} vs {p1}"


class TestClassifyWeather:
    """WMO weathercode → 카테고리 매핑 검증."""

    @pytest.mark.parametrize(
        "code,expected_category",
        [
            (0, "clear"),
            (1, "clear"),
            (3, "cloudy"),
            (45, "cloudy"),
            (61, "rain"),
            (71, "snow"),
            (82, "rain"),
            (95, "rain"),
            (999, "unknown"),
        ],
    )
    def test_category_mapping(self, code: int, expected_category: str) -> None:
        _, _, category = bias.classify_weather(code)
        assert category == expected_category


class TestApplyBiasHelpers:
    """apply_moon_bias / apply_weather_bias / _clamp_multipliers 직접 검증."""

    def test_full_moon_boosts_even(self) -> None:
        """보름(phase≈0.5)에서 짝수 번호가 홀수 대비 강해진다."""
        mult = {n: 1.0 for n in range(1, 46)}
        reasons: list[str] = []
        bias.apply_moon_bias(mult, 0.5, reasons)
        bias._clamp_multipliers(mult)
        assert mult[2] > mult[1]
        assert mult[44] > mult[45]

    def test_new_moon_boosts_odd(self) -> None:
        """신월(phase≈0.0)에서 홀수 번호가 짝수 대비 강해진다."""
        mult = {n: 1.0 for n in range(1, 46)}
        reasons: list[str] = []
        bias.apply_moon_bias(mult, 0.01, reasons)
        bias._clamp_multipliers(mult)
        assert mult[1] > mult[2]
        assert mult[45] > mult[44]

    def test_rain_boosts_low_range(self) -> None:
        """비/눈 카테고리는 1~15 범위를 부스트한다."""
        mult = {n: 1.0 for n in range(1, 46)}
        reasons: list[str] = []
        bias.apply_weather_bias(mult, "rain", temperature=10.0, reason_lines=reasons)
        bias._clamp_multipliers(mult)
        assert mult[5] > mult[35]

    def test_clear_boosts_middle_range(self) -> None:
        mult = {n: 1.0 for n in range(1, 46)}
        reasons: list[str] = []
        bias.apply_weather_bias(mult, "clear", temperature=20.0, reason_lines=reasons)
        bias._clamp_multipliers(mult)
        assert mult[20] > mult[5]
        assert mult[20] > mult[40]

    def test_cloudy_boosts_high_range(self) -> None:
        mult = {n: 1.0 for n in range(1, 46)}
        reasons: list[str] = []
        bias.apply_weather_bias(mult, "cloudy", temperature=15.0, reason_lines=reasons)
        bias._clamp_multipliers(mult)
        assert mult[40] > mult[10]

    def test_clamp_enforces_range(self) -> None:
        mult = {n: 5.0 for n in range(1, 46)}
        bias._clamp_multipliers(mult)
        assert all(v == bias.BIAS_MAX for v in mult.values())

        mult = {n: 0.1 for n in range(1, 46)}
        bias._clamp_multipliers(mult)
        assert all(v == bias.BIAS_MIN for v in mult.values())


class TestGetBias:
    """get_bias 통합 동작 검증 (네트워크 차단 하에)."""

    def test_disabled_both_returns_fallback(self) -> None:
        info = bias.get_bias(cache_path=None, use_moon=False, use_weather=False)
        assert info.source == "fallback"
        assert all(v == 1.0 for v in info.multipliers.values())

    def test_moon_only_works_offline(self, monkeypatch) -> None:
        """날씨 API 를 차단해도 달 바이어스는 동작한다."""
        monkeypatch.setattr(bias, "fetch_weather", lambda **kwargs: None)
        info = bias.get_bias(cache_path=None, use_moon=True, use_weather=True)
        assert info.source == "live"
        assert info.phase_name != ""
        assert info.weather_name == ""  # 날씨 차단됨
        assert len(info.multipliers) == 45

    def test_multipliers_are_within_clamp_range(self, monkeypatch) -> None:
        monkeypatch.setattr(
            bias,
            "fetch_weather",
            lambda **kwargs: {"temperature": -10.0, "weathercode": 71},
        )
        info = bias.get_bias(cache_path=None, use_moon=True, use_weather=True)
        assert info.source == "live"
        for num, value in info.multipliers.items():
            assert bias.BIAS_MIN <= value <= bias.BIAS_MAX, (
                f"번호 {num} 의 계수 {value} 가 범위를 벗어났습니다."
            )

    def test_cache_roundtrip(self, tmp_path, monkeypatch) -> None:
        """캐시 파일 생성 후 같은 날짜 재호출 시 source='cache' 로 반환."""
        cache_path = str(tmp_path / "bias_cache.json")
        monkeypatch.setattr(
            bias,
            "fetch_weather",
            lambda **kwargs: {"temperature": 20.0, "weathercode": 0},
        )

        info1 = bias.get_bias(cache_path=cache_path)
        assert info1.source == "live"
        assert os.path.exists(cache_path)

        info2 = bias.get_bias(cache_path=cache_path)
        assert info2.source == "cache"
        assert info2.summary == info1.summary

    def test_weather_fetch_failure_still_returns_info(self, monkeypatch) -> None:
        """날씨 API 실패해도 달 위상으로는 동작하며 예외 없음."""
        monkeypatch.setattr(bias, "fetch_weather", lambda **kwargs: None)
        info = bias.get_bias(cache_path=None)
        assert info is not None
        assert all(bias.BIAS_MIN <= v <= bias.BIAS_MAX for v in info.multipliers.values())
