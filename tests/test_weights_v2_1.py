"""v2.2.0 3축 가중치 모델 테스트 모듈.

v2.1.x 의 콜드 보정(최근 N 회차 미출현 번호 부스트)은 도박사의 오류이며
적중률에 효과가 없음이 백테스트로 확인되어 v2.2.0 에서 제거되었다.
이 모듈은 콜드 제거 후 3축(균등 0.20 + 빈도 0.40 + 최근성 0.40) 모델을 검증한다.
"""

import logging

import pytest

from cfg import config
from tests.conftest import Lotto


def _make_instance(tmp_path):
    """conftest 의 _DummyResponse 의존 없이 가벼운 Lotto 인스턴스를 만든다."""
    instance = Lotto.__new__(Lotto)
    instance.log = logging.getLogger("test_v2_2")
    instance.historical_data = []
    instance.weights = {}
    instance.bias_info = None
    instance.data_dir = str(tmp_path)
    return instance


class TestColdRemoved:
    """v2.2.0 — 콜드 보정이 더 이상 가중치에 적용되지 않아야 한다."""

    def test_unappeared_number_gets_no_cold_boost(self, tmp_path, monkeypatch) -> None:
        """최근 윈도우에 한 번도 안 나온 번호라도 별도 콜드 부스트를 받지 않는다.

        등장 이력이 전혀 없는 번호의 가중치는 균등 베이스(0.20)와 정확히 같아야 한다
        (빈도 0, 최근성 0, 콜드 없음).
        """
        monkeypatch.setattr(config.LottoConfig, "bias_enabled", False)

        instance = _make_instance(tmp_path)
        # 1~10 회차 모두 동일 번호만 등장 → 그 외 번호(예: 42)는 이력 전무
        for i in range(1, 11):
            instance.historical_data.append(
                {
                    "round": i,
                    "numbers": [7, 8, 9, 10, 11, 12],
                    "bonus": 13,
                    "date": f"2020-01-{i:02d}",
                }
            )
        instance.calculate_weights()

        # 42: freq 0 + recency 0 + 균등 0.20 = 0.20 (콜드 보정 없음)
        assert instance.weights[42] == pytest.approx(0.20, abs=0.001)

    def test_config_has_no_cold_attribute(self) -> None:
        """v2.2.0 설정에는 콜드 관련 속성이 존재하지 않아야 한다."""
        assert not hasattr(config.LottoConfig, "weight_cold")
        assert not hasattr(config.LottoConfig, "recent_cold_window")


class TestBiasIsDisplayOnly:
    """바이어스가 self.weights 에 곱해지면 안 된다 (v2.1.0~ 정책)."""

    def test_bias_does_not_modify_weights(self, tmp_path, monkeypatch) -> None:
        """bias_module.get_bias 가 1.0 이 아닌 multiplier 를 돌려줘도
        가중치 값에는 영향을 주면 안 된다."""
        import lib.bias as bias_module

        # bias 가 모든 번호에 2배 multiplier 를 주는 가짜 응답
        class _FakeBiasInfo:
            multipliers = {n: 2.0 for n in range(1, 46)}
            summary = "test"
            reason_lines: list[str] = []
            source = "fake"

        monkeypatch.setattr(bias_module, "get_bias", lambda **kwargs: _FakeBiasInfo())
        monkeypatch.setattr(config.LottoConfig, "bias_enabled", True)

        instance = _make_instance(tmp_path)
        instance.historical_data = [
            {
                "round": i,
                "numbers": [1, 2, 3, 4, 5, 6],
                "bonus": 7,
                "date": f"2020-01-{i:02d}",
            }
            for i in range(1, 11)
        ]
        instance.calculate_weights()

        # bias_info 는 채워지지만 weights 는 2 배가 되어선 안 된다.
        assert instance.bias_info is not None
        assert instance.bias_info.source == "fake"
        # 1 번 번호: 균등 0.20 + freq_norm 1.0*0.40 + rec_norm 1.0*0.40 = 1.0
        # 바이어스가 곱해졌다면 2.0 이었을 것.
        assert instance.weights[1] == pytest.approx(1.0, abs=0.001)


class TestWeightAxisSum:
    """3축 합산 비율 검증 (균등 0.20 + 빈도 0.40 + 최근성 0.40)."""

    def test_max_possible_weight_equals_sum_of_axes(self, tmp_path, monkeypatch) -> None:
        """모든 축이 max=1.0 인 번호는 가중치 = 1.0 이어야 한다."""
        monkeypatch.setattr(config.LottoConfig, "bias_enabled", False)

        instance = _make_instance(tmp_path)
        instance.historical_data = [
            {"round": 1, "numbers": [1, 2, 3, 4, 5, 6], "bonus": 7, "date": "2020-01-01"}
        ]
        instance.calculate_weights()
        # 등장 안 한 번호 (예: 45) → 균등 0.20 + 0 + 0 = 0.20
        assert instance.weights[45] == pytest.approx(0.20, abs=0.001)
        # 등장한 번호 (예: 1) → 0.20 + freq(1/1*0.40) + rec(1/1*0.40) = 1.0
        assert instance.weights[1] == pytest.approx(1.0, abs=0.001)
