"""가중치 계산 단위 테스트 모듈."""

import pytest
from tests.conftest import Lotto


class TestCalculateWeights:
    """Lotto.calculate_weights 메서드 테스트 클래스."""

    def test_weights_all_numbers_covered(self, lotto_with_data) -> None:
        """가중치 딕셔너리가 1~45 모든 번호를 포함해야 한다."""
        assert set(lotto_with_data.weights.keys()) == set(range(1, 46))

    def test_weights_positive(self, lotto_with_data) -> None:
        """모든 번호의 가중치가 0보다 커야 한다."""
        for num, weight in lotto_with_data.weights.items():
            assert weight >= 0, f"번호 {num}의 가중치가 음수입니다: {weight}"

    def test_weights_are_float(self, lotto_with_data) -> None:
        """가중치 값이 float 타입이어야 한다."""
        for weight in lotto_with_data.weights.values():
            assert isinstance(weight, float)

    def test_empty_data_no_crash(self, lotto_instance) -> None:
        """데이터가 없을 때 calculate_weights가 예외 없이 종료해야 한다."""
        lotto_instance.historical_data = []
        lotto_instance.calculate_weights()
        assert lotto_instance.weights == {}

    def test_weights_reset_on_recalculate(self, lotto_with_data) -> None:
        """재계산 시 기존 가중치가 갱신되어야 한다."""
        first_weights = dict(lotto_with_data.weights)
        # 데이터 변경 후 재계산
        lotto_with_data.historical_data.append(
            {
                "round": 999,
                "numbers": [1, 2, 3, 4, 5, 6],
                "bonus": 7,
                "date": "2024-01-01",
            }
        )
        lotto_with_data.calculate_weights()
        # 가중치가 변경되었어야 함 (데이터 추가로 인해)
        assert lotto_with_data.weights != first_weights

    def test_frequent_number_higher_weight(self) -> None:
        """자주 등장한 번호의 가중치가 더 높아야 한다."""
        from tests.conftest import Lotto

        instance = Lotto.__new__(Lotto)
        instance.historical_data = []
        # 번호 7이 모든 회차에 등장, 번호 42는 한 번만 등장
        for i in range(1, 11):
            instance.historical_data.append(
                {
                    "round": i,
                    "numbers": [7, 8, 9, 10, 11, 12],
                    "bonus": 13,
                    "date": f"2020-01-{i:02d}",
                }
            )
        instance.historical_data.append(
            {
                "round": 11,
                "numbers": [42, 8, 9, 10, 11, 12],
                "bonus": 13,
                "date": "2020-01-11",
            }
        )
        instance.weights = {}

        import logging

        instance.log = logging.getLogger("test")
        instance.calculate_weights()

        assert instance.weights[7] > instance.weights[42]
