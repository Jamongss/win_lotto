"""receiving_input 메서드 단위 테스트 모듈."""

import pytest
from tests.conftest import Lotto


class TestReceivingInput:
    """Lotto.receiving_input 메서드 테스트 클래스."""

    def test_empty_input_returns_empty_list(self, lotto_instance, monkeypatch) -> None:
        """빈 입력 시 빈 리스트를 반환해야 한다."""
        monkeypatch.setattr("builtins.input", lambda _: "")
        result = lotto_instance.receiving_input()
        assert result == []

    def test_auto_input_returns_empty_list(self, lotto_instance, monkeypatch) -> None:
        """'AUTO' 입력 시 빈 리스트를 반환해야 한다."""
        monkeypatch.setattr("builtins.input", lambda _: "AUTO")
        result = lotto_instance.receiving_input()
        assert result == []

    def test_auto_lowercase_returns_empty_list(self, lotto_instance, monkeypatch) -> None:
        """'auto' 소문자 입력 시도 빈 리스트를 반환해야 한다."""
        monkeypatch.setattr("builtins.input", lambda _: "auto")
        result = lotto_instance.receiving_input()
        assert result == []

    def test_number_input_returns_list(self, lotto_instance, monkeypatch) -> None:
        """번호 입력 시 해당 번호 문자열 목록을 반환해야 한다."""
        monkeypatch.setattr("builtins.input", lambda _: "1 2 3")
        result = lotto_instance.receiving_input()
        assert result == ["1", "2", "3"]

    def test_single_number_input(self, lotto_instance, monkeypatch) -> None:
        """단일 번호 입력 시 길이 1의 리스트를 반환해야 한다."""
        monkeypatch.setattr("builtins.input", lambda _: "7")
        result = lotto_instance.receiving_input()
        assert result == ["7"]

    def test_exit_command_exits(self, lotto_instance, monkeypatch) -> None:
        """'exit' 입력 시 SystemExit이 발생해야 한다."""
        monkeypatch.setattr("builtins.input", lambda _: "exit")
        with pytest.raises(SystemExit):
            lotto_instance.receiving_input()

    def test_quit_command_exits(self, lotto_instance, monkeypatch) -> None:
        """'quit' 입력 시 SystemExit이 발생해야 한다."""
        monkeypatch.setattr("builtins.input", lambda _: "quit")
        with pytest.raises(SystemExit):
            lotto_instance.receiving_input()

    def test_zero_command_exits(self, lotto_instance, monkeypatch) -> None:
        """'0' 입력 시 SystemExit이 발생해야 한다."""
        monkeypatch.setattr("builtins.input", lambda _: "0")
        with pytest.raises(SystemExit):
            lotto_instance.receiving_input()

    def test_bye_command_exits(self, lotto_instance, monkeypatch) -> None:
        """'bye' 입력 시 SystemExit이 발생해야 한다."""
        monkeypatch.setattr("builtins.input", lambda _: "bye")
        with pytest.raises(SystemExit):
            lotto_instance.receiving_input()

    def test_q_command_exits(self, lotto_instance, monkeypatch) -> None:
        """'q' 입력 시 SystemExit이 발생해야 한다."""
        monkeypatch.setattr("builtins.input", lambda _: "q")
        with pytest.raises(SystemExit):
            lotto_instance.receiving_input()

    def test_auto_in_tokens_returns_empty_list(self, lotto_instance, monkeypatch) -> None:
        """토큰 중 AUTO가 포함된 경우 빈 리스트를 반환해야 한다."""
        monkeypatch.setattr("builtins.input", lambda _: "1 AUTO 3")
        result = lotto_instance.receiving_input()
        assert result == []
