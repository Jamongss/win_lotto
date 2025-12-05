#!/usr/bin/python
# -*- coding:utf-8 -*-

"""Test script for incremental update"""

import sys
import os
import csv
import time

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lotto import Lotto

def test_incremental_update():
    print("=" * 80)
    print("증분 업데이트 테스트")
    print("=" * 80)

    # 1. CSV 파일에서 마지막 5개 회차 삭제
    print("\n[준비] CSV 파일에서 마지막 5개 회차 삭제...")
    data_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'lotto_history.csv')

    if not os.path.exists(data_file):
        print("✗ CSV 파일이 없습니다. 먼저 test_csv_cache.py를 실행해주세요.")
        return

    # CSV 읽기
    rows = []
    with open(data_file, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        rows = list(reader)

    original_count = len(rows) - 1  # 헤더 제외
    print(f"  원본 회차 수: {original_count}")

    # 마지막 5개 제거
    rows_to_keep = rows[:-5]
    new_count = len(rows_to_keep) - 1  # 헤더 제외

    # CSV 다시 쓰기
    with open(data_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerows(rows_to_keep)

    print(f"  수정 후 회차 수: {new_count}")
    print(f"  삭제된 회차: {original_count - new_count}개")

    # 2. 증분 업데이트 테스트
    print("\n[테스트] 증분 업데이트 실행...")
    print("-" * 80)
    start_time = time.time()

    lotto = Lotto()
    success = lotto.load_and_update_data()

    elapsed_time = time.time() - start_time

    if success:
        print(f"\n✓ 성공: {len(lotto.historical_data)}개 회차 데이터")
        print(f"✓ 소요 시간: {elapsed_time:.2f}초")
        print(f"✓ 최종 회차: {lotto.historical_data[-1]['round']} - {lotto.historical_data[-1]['numbers']}")
        print(f"✓ 회차 복구 확인: {len(lotto.historical_data) == original_count}")
    else:
        print("✗ 실패")
        return

    # 3. 번호 추천 테스트
    print("\n[테스트] 업데이트된 데이터로 번호 추천")
    print("-" * 80)

    lotto.calculate_weights()

    print("추천 번호 (3세트):")
    for i in range(3):
        numbers = lotto.lotto_num_generator([])
        print(f"  세트 {i+1}: {numbers}")

    print("\n" + "=" * 80)
    print("✓ 모든 테스트 완료!")
    print("=" * 80)

if __name__ == '__main__':
    test_incremental_update()
