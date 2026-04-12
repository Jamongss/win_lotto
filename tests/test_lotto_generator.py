"""lotto_num_generator 메서드 단위 테스트 모듈."""

import pytest
from tests.conftest import Lotto


class TestLottoNumGenerator:
    """Lotto.lotto_num_generator 메서드 테스트 클래스."""

    def test_returns_six_numbers(self, lotto_with_data) -> None:
        """자동 생성 시 항상 6개 번호를 반환해야 한다."""
        result = lotto_with_data.lotto_num_generator([])
        assert len(result) == 6

    def test_numbers_in_valid_range(self, lotto_with_data) -> None:
        """생성된 번호는 모두 1~45 범위여야 한다."""
        result = lotto_with_data.lotto_num_generator([])
        assert all(1 <= n <= 45 for n in result)

    def test_no_duplicates(self, lotto_with_data) -> None:
        """생성된 번호에 중복이 없어야 한다."""
        result = lotto_with_data.lotto_num_generator([])
        assert len(result) == len(set(result))

    def test_sorted_ascending(self, lotto_with_data) -> None:
        """결과가 오름차순으로 정렬되어야 한다."""
        result = lotto_with_data.lotto_num_generator([])
        assert result == sorted(result)

    def test_manual_numbers_preserved(self, lotto_with_data) -> None:
        """수동 입력 번호가 결과에 포함되어야 한다."""
        manual = [3, 7, 15]
        result = lotto_with_data.lotto_num_generator(manual)
        for num in manual:
            assert num in result

    def test_six_manual_numbers(self, lotto_with_data) -> None:
        """6개 번호를 직접 입력하면 그대로 반환되어야 한다."""
        manual = [1, 2, 3, 4, 5, 6]
        result = lotto_with_data.lotto_num_generator(manual)
        assert sorted(result) == sorted(manual)

    def test_invalid_numbers_excluded(self, lotto_with_data) -> None:
        """유효하지 않은 번호(0, 46 등)는 결과에서 제외되어야 한다."""
        result = lotto_with_data.lotto_num_generator([0, 46])
        assert 0 not in result
        assert 46 not in result
        assert len(result) == 6

    def test_random_fallback_without_weights(self, lotto_instance) -> None:
        """가중치 없을 때도 6개 번호를 반환해야 한다."""
        lotto_instance.weights = {}
        result = lotto_instance.lotto_num_generator([])
        assert len(result) == 6
        assert all(1 <= n <= 45 for n in result)
        assert len(set(result)) == 6
