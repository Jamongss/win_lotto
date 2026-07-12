#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""중복 실행 방지(single instance) 모듈.

localhost TCP 포트를 잠금(lock)으로 사용한다.

- 첫 번째 인스턴스: 포트 바인드에 성공하고, 리스너 스레드가
  이후 인스턴스의 SHOW 신호를 받아 기존 창을 앞으로 올린다.
- 두 번째 인스턴스: 바인드에 실패하면 기존 인스턴스에 SHOW 신호를
  보내고 스스로 종료한다.

포트를 다른 프로그램이 점유했지만 핸드셰이크(ACK)가 없으면
기존 인스턴스가 아니라고 판단하고 잠금 없이 실행을 허용한다.
"""

from __future__ import annotations

import socket
import threading
from typing import Callable, Optional

# 핸드셰이크 메시지 — 우리 앱임을 확인하는 용도
_MSG_SHOW: bytes = b"LOTTO_SHOW"
_MSG_ACK: bytes = b"LOTTO_ACK"
_HANDSHAKE_TIMEOUT: float = 2.0


class SingleInstanceGuard:
    """localhost 포트 기반 중복 실행 방지 장치.

    Attributes:
        port (int): 잠금으로 사용할 localhost TCP 포트.
    """

    def __init__(self, port: int) -> None:
        """가드를 초기화한다.

        Args:
            port (int): 잠금으로 사용할 localhost TCP 포트.
        """
        self.port: int = port
        self._sock: Optional[socket.socket] = None
        self._listener: Optional[threading.Thread] = None
        self._closed: bool = False

    def acquire(self) -> bool:
        """잠금 포트를 확보한다.

        Returns:
            bool: True면 이 프로세스가 첫 인스턴스(또는 잠금 불가 시
                단독 실행 허용), False면 이미 실행 중인 인스턴스 존재.
        """
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.bind(("127.0.0.1", self.port))
            sock.listen(1)
            self._sock = sock
            return True
        except OSError:
            # 포트 점유됨 — 기존 인스턴스인지 핸드셰이크로 확인
            if self._notify_existing():
                return False
            # 우리 앱이 아닌 다른 프로그램이 포트 사용 중 → 잠금 없이 실행
            return True

    def _notify_existing(self) -> bool:
        """기존 인스턴스에 SHOW 신호를 보낸다.

        Returns:
            bool: 기존 인스턴스가 ACK로 응답하면 True.
        """
        try:
            with socket.create_connection(
                ("127.0.0.1", self.port), timeout=_HANDSHAKE_TIMEOUT
            ) as conn:
                conn.sendall(_MSG_SHOW)
                conn.settimeout(_HANDSHAKE_TIMEOUT)
                return conn.recv(32) == _MSG_ACK
        except OSError:
            return False

    def start_listener(self, on_show: Callable[[], None]) -> None:
        """SHOW 신호 수신 리스너 스레드를 시작한다.

        Args:
            on_show (Callable[[], None]): 신호 수신 시 호출할 콜백.
                GUI 스레드 안전성은 호출 측에서 보장해야 한다
                (예: ``app.after(0, ...)``).
        """
        if self._sock is None:
            return

        def _loop() -> None:
            while not self._closed:
                try:
                    conn, _ = self._sock.accept()  # type: ignore[union-attr]
                except OSError:
                    break  # 소켓이 닫힘 → 종료
                try:
                    conn.settimeout(_HANDSHAKE_TIMEOUT)
                    if conn.recv(32) == _MSG_SHOW:
                        conn.sendall(_MSG_ACK)
                        on_show()
                except OSError:
                    pass
                finally:
                    conn.close()

        self._listener = threading.Thread(
            target=_loop, name="single-instance-listener", daemon=True
        )
        self._listener.start()

    def release(self) -> None:
        """잠금 포트를 해제한다."""
        self._closed = True
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None
