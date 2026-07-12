#!/usr/bin/python
# -*- coding:utf-8 -*-

"""로깅 유틸리티 모듈."""

__author__ = "MINDsLAB"
__date__ = "creation: 2023-03-03, modification: 0000-00-00"

###########
# imports #
###########
import os
import sys
import time
import logging
import logging.handlers


#######
# def #
#######
def get_timed_rotating_logger(**kwargs) -> logging.Logger:
    """시간 기반 로테이팅 파일 로거를 생성하여 반환합니다.

    Args:
        **kwargs: 로거 설정 인수.
            logger_name (str): 로거 이름.
            log_dir_path (str): 로그 파일 저장 디렉토리 경로.
            log_file_name (str): 로그 파일 이름.
            backup_count (int): 백업 파일 최대 개수.
            log_level (str): 로그 레벨 문자열 ('debug', 'info', 'warning', 'error', 'critical').

    Returns:
        logging.Logger: 설정이 완료된 로거 인스턴스.

    Raises:
        OSError: 로그 디렉토리 생성에 실패한 경우.
    """
    log_dir_path: str = kwargs.get("log_dir_path", "")
    if not os.path.exists(log_dir_path):
        try:
            os.makedirs(log_dir_path)
        except OSError:
            time.sleep(1)
            os.makedirs(log_dir_path)

    logger = logging.getLogger(kwargs.get("logger_name"))
    log_level_str: str = (kwargs.get("log_level") or "debug").lower()

    log_level_map: dict[str, int] = {
        "info": logging.INFO,
        "warning": logging.WARNING,
        "error": logging.ERROR,
        "critical": logging.CRITICAL,
    }
    log_level: int = log_level_map.get(log_level_str, logging.DEBUG)

    logger.setLevel(log_level)
    ch = logging.handlers.TimedRotatingFileHandler(
        os.path.join(log_dir_path, kwargs.get("log_file_name", "")),
        when="midnight",
        interval=1,
        backupCount=kwargs.get("backup_count", 5),
        encoding=None,
        delay=False,
        utc=False,
    )
    ch.setLevel(log_level)

    formatter = logging.Formatter(
        fmt="%(asctime)s.%(msecs)03d - %(levelname)s[%(lineno)d] - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    ch.setFormatter(formatter)
    logger.addHandler(ch)

    st = logging.StreamHandler(sys.stdout)
    st.setFormatter(formatter)
    st.setLevel(logging.DEBUG)
    logger.addHandler(st)

    return logger


def set_logger(**kwargs) -> logging.Logger:
    """파일 핸들러를 사용하는 기본 로거를 생성하여 반환합니다.

    Args:
        **kwargs: 로거 설정 인수.
            logger_name (str): 로거 이름.
            log_dir_path (str): 로그 파일 저장 디렉토리 경로.
            log_file_name (str): 로그 파일 이름.
            log_level (str): 로그 레벨 문자열 ('debug', 'info', 'warning', 'error', 'critical').

    Returns:
        logging.Logger: 설정이 완료된 로거 인스턴스.

    Raises:
        OSError: 로그 디렉토리 생성에 실패한 경우.
    """
    log_dir_path: str = kwargs.get("log_dir_path", "")
    if not os.path.exists(log_dir_path):
        os.makedirs(log_dir_path)

    logger = logging.getLogger(kwargs.get("logger_name"))
    log_level_str: str = (kwargs.get("log_level") or "debug").lower()

    log_level_map: dict[str, int] = {
        "info": logging.INFO,
        "warning": logging.WARNING,
        "error": logging.ERROR,
        "critical": logging.CRITICAL,
    }
    log_level: int = log_level_map.get(log_level_str, logging.DEBUG)

    logger.setLevel(log_level)

    log_file_path: str = os.path.join(log_dir_path, kwargs.get("log_file_name", ""))
    handler = logging.FileHandler(log_file_path)
    handler.setLevel(log_level)

    formatter = logging.Formatter(
        fmt="%(asctime)s - %(levelname)s[%(lineno)d] - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)  # 오타 수정: addhandler -> addHandler

    return logger
