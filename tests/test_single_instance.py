#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""lib/single_instance.py 단위 테스트."""

from __future__ import annotations

import socket
import threading

import pytest

from lib.single_instance import SingleInstanceGuard


def _free_port() -> int:
    """테스트용 미사용 포트 번호를 하나 얻는다.

    Returns:
        int: 현재 비어 있는 localhost TCP 포트.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class TestSingleInstanceGuard:
    """SingleInstanceGuard 동작 검증."""

    def test_first_instance_acquires(self) -> None:
        """첫 인스턴스는 잠금 확보에 성공한다."""
        guard = SingleInstanceGuard(_free_port())
        try:
            assert guard.acquire() is True
        finally:
            guard.release()

    def test_second_instance_fails_and_notifies(self) -> None:
        """두 번째 인스턴스는 acquire 실패하고 기존 창 콜백이 호출된다."""
        port = _free_port()
        shown = threading.Event()

        first = SingleInstanceGuard(port)
        assert first.acquire() is True
        first.start_listener(shown.set)
        try:
            second = SingleInstanceGuard(port)
            assert second.acquire() is False
            assert shown.wait(timeout=3.0), "SHOW 콜백이 호출되지 않았습니다"
        finally:
            first.release()

    def test_release_frees_port(self) -> None:
        """release 후에는 같은 포트로 다시 잠금을 잡을 수 있다."""
        port = _free_port()
        first = SingleInstanceGuard(port)
        assert first.acquire() is True
        first.release()

        second = SingleInstanceGuard(port)
        try:
            assert second.acquire() is True
        finally:
            second.release()

    def test_foreign_server_on_port_allows_run(self) -> None:
        """포트를 다른 프로그램이 점유해도(ACK 없음) 실행은 허용된다."""
        port = _free_port()
        foreign = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        foreign.bind(("127.0.0.1", port))
        foreign.listen(1)

        def _accept_silent() -> None:
            try:
                conn, _ = foreign.accept()
                conn.close()  # ACK 없이 즉시 닫음
            except OSError:
                pass

        thread = threading.Thread(target=_accept_silent, daemon=True)
        thread.start()
        try:
            guard = SingleInstanceGuard(port)
            assert guard.acquire() is True  # 잠금 없이 단독 실행 허용
            guard.release()
        finally:
            foreign.close()

    def test_listener_survives_probe_connection(self) -> None:
        """SHOW 가 아닌 접속(포트 스캔 등)에도 리스너가 계속 동작한다."""
        port = _free_port()
        shown = threading.Event()

        first = SingleInstanceGuard(port)
        assert first.acquire() is True
        first.start_listener(shown.set)
        try:
            # 아무 데이터 없이 연결만 했다 끊는 프로브
            with socket.create_connection(("127.0.0.1", port), timeout=2.0):
                pass
            # 이후 정상 SHOW 신호는 여전히 처리되어야 한다
            second = SingleInstanceGuard(port)
            assert second.acquire() is False
            assert shown.wait(timeout=3.0)
        finally:
            first.release()
