#!/usr/bin/python
# -*- coding:utf-8 -*-

class LottoConfig(object):
    logger_name = 'Lotto'
    log_dir_path = 'logs'
    log_file_name = 'lotto_number.log'
    backup_count = 5
    log_level = 'info'

    # API 설정
    use_all_rounds = True  # True: 전체 역대 데이터, False: 최근 데이터만
    recent_rounds = 100  # use_all_rounds가 False일 때 수집할 회차 수
    api_timeout = 10  # API 요청 타임아웃 (초) - 홈페이지 개편 후 응답 느림

    # 데이터 캐싱 설정
    data_dir_path = 'data'  # 데이터 저장 디렉토리
    data_file_name = 'lotto_history.csv'  # 역대 당첨번호 CSV 파일명
