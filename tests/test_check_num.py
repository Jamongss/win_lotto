"""check_num 메서드 단위 테스트 모듈."""

import pytest
from tests.conftest import Lotto


class TestCheckNum:
    """Lotto.check_num 정적 메서드 테스트 클래스."""

    def test_all_valid(self) -> None:
        """모든 번호가 유효한 경우 무효 목록이 비어야 한다."""
        valid, invalid = Lotto.check_num([1, 10, 20, 30, 40, 45])
        assert valid == [1, 10, 20, 30, 40, 45]
        assert invalid == []

    def test_all_invalid(self) -> None:
        """모든 번호가 무효인 경우 유효 목록이 비어야 한다."""
        valid, invalid = Lotto.check_num([0, 46, -1, 100])
        assert valid == []
        assert sorted(invalid) == sorted([0, 46, -1, 100])

    def test_mixed_valid_invalid(self) -> None:
        """유효/무효 번호가 혼재할 때 올바르게 분리되어야 한다."""
        valid, invalid = Lotto.check_num([0, 1, 45, 46])
        assert set(valid) == {1, 45}
        assert set(invalid) == {0, 46}

    def test_boundary_values(self) -> None:
        """경계값 1과 45는 유효, 0과 46은 무효여야 한다."""
        valid, invalid = Lotto.check_num([0, 1, 45, 46])
        assert 1 in valid
        assert 45 in valid
        assert 0 in invalid
        assert 46 in invalid

    def test_empty_list(self) -> None:
        """빈 리스트 입력 시 빈 결과를 반환해야 한다."""
        valid, invalid = Lotto.check_num([])
        assert valid == []
        assert invalid == []

    def test_invalid_sorted(self) -> None:
        """무효 번호 목록은 오름차순 정렬되어야 한다."""
        _, invalid = Lotto.check_num([100, 50, 0, -5])
        assert invalid == sorted(invalid)

    def test_returns_tuple(self) -> None:
        """반환 타입이 tuple이어야 한다."""
        result = Lotto.check_num([1, 2, 3])
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_does_not_mutate_input(self) -> None:
        """입력 리스트를 변경하지 않아야 한다."""
        original = [0, 10, 46]
        Lotto.check_num(original)
        assert original == [0, 10, 46]
