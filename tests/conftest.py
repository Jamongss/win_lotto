"""pytest 공통 fixture 모듈."""

import sys
import os

import pytest

# 프로젝트 루트를 sys.path에 추가
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

# importlib로 확장자 없는 lotto 파일 임포트 (SourceFileLoader 사용)
import importlib.util
import importlib.machinery

_LOTTO_PATH = os.path.join(_PROJECT_ROOT, "lotto")
if not os.path.exists(_LOTTO_PATH):
    raise ImportError(f"lotto 파일을 찾을 수 없습니다: {_LOTTO_PATH}")

_loader = importlib.machinery.SourceFileLoader("lotto_module", _LOTTO_PATH)
_spec = importlib.util.spec_from_loader("lotto_module", _loader)
lotto_module = importlib.util.module_from_spec(_spec)
sys.modules["lotto_module"] = lotto_module
_spec.loader.exec_module(lotto_module)
Lotto = lotto_module.Lotto


@pytest.fixture
def lotto_instance(tmp_path, monkeypatch):
    """API 호출 없이 Lotto 인스턴스를 생성하는 fixture.

    Args:
        tmp_path: pytest 임시 디렉토리 fixture.
        monkeypatch: pytest monkeypatch fixture.

    Returns:
        Lotto: 초기화된 Lotto 인스턴스 (세션 초기화 생략).
    """
    # _create_session에서 네트워크 호출 방지
    monkeypatch.setattr(
        "requests.Session.get",
        lambda self, *args, **kwargs: _DummyResponse(),
    )
    instance = Lotto.__new__(Lotto)

    # 로거 설정 (임시 디렉토리 사용)
    from lib import logger
    from cfg import config

    instance.log = logger.get_timed_rotating_logger(
        logger_name="test_lotto",
        log_dir_path=str(tmp_path / "logs"),
        log_file_name="test.log",
        backup_count=1,
        log_level="debug",
    )
    instance.exit_list = ["0", "exit", "quit", "bye", "q"]
    instance.auto_str = "AUTO"
    instance.api_url = "https://www.dhlottery.co.kr/lt645/selectPstLt645InfoNew.do"
    instance.base_url = "https://www.dhlottery.co.kr/"
    instance.historical_data = []
    instance.weights = {}
    instance.data_dir = str(tmp_path / "data")
    instance.data_file = str(tmp_path / "data" / "lotto_history.csv")
    os.makedirs(instance.data_dir, exist_ok=True)

    import requests

    session = requests.Session()
    instance.session = session

    return instance


@pytest.fixture
def lotto_with_data(lotto_instance):
    """샘플 역대 데이터가 로드된 Lotto 인스턴스 fixture.

    Args:
        lotto_instance: lotto_instance fixture.

    Returns:
        Lotto: historical_data와 weights가 채워진 Lotto 인스턴스.
    """
    lotto_instance.historical_data = [
        {
            "round": i,
            "numbers": [(i * j) % 45 + 1 for j in range(1, 7)],
            "bonus": (i * 7) % 45 + 1,
            "date": f"2020-01-{(i % 28) + 1:02d}",
        }
        for i in range(1, 51)
    ]
    # 중복 제거: 각 회차 번호에 중복이 없도록 보정
    for entry in lotto_instance.historical_data:
        seen = set()
        nums = []
        val = 1
        for n in entry["numbers"]:
            while n in seen:
                n = n % 45 + 1
                val += 1
            seen.add(n)
            nums.append(n)
        entry["numbers"] = nums

    lotto_instance.calculate_weights()
    return lotto_instance


class _DummyResponse:
    """네트워크 요청을 대체하는 더미 응답 클래스."""

    status_code: int = 200

    def raise_for_status(self) -> None:
        """상태 코드 확인 (더미)."""
        pass
