#!/usr/bin/python
# -*- coding:utf-8 -*-

"""Test script for CSV caching system"""

import sys
import os
import time

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lotto import Lotto

def test_csv_caching():
    print("=" * 80)
    print("CSV 캐싱 시스템 테스트")
    print("=" * 80)

    # 테스트 1: 첫 실행 (전체 데이터 수집 및 CSV 저장)
    print("\n[테스트 1] 첫 실행 - 전체 데이터 수집 및 CSV 저장")
    print("-" * 80)
    start_time = time.time()

    lotto1 = Lotto()
    success = lotto1.load_and_update_data()

    elapsed_time = time.time() - start_time

    if success:
        print(f"\n✓ 성공: {len(lotto1.historical_data)}개 회차 데이터")
        print(f"✓ 소요 시간: {elapsed_time:.2f}초")
        print(f"✓ 첫 회차: {lotto1.historical_data[0]['round']} - {lotto1.historical_data[0]['numbers']}")
        print(f"✓ 최신 회차: {lotto1.historical_data[-1]['round']} - {lotto1.historical_data[-1]['numbers']}")

        # CSV 파일 확인
        if os.path.exists(lotto1.data_file):
            file_size = os.path.getsize(lotto1.data_file)
            print(f"✓ CSV 파일 생성: {lotto1.data_file} ({file_size} bytes)")
    else:
        print("✗ 실패")
        return

    # 테스트 2: 두 번째 실행 (CSV에서 로드)
    print("\n\n[테스트 2] 두 번째 실행 - CSV에서 빠르게 로드")
    print("-" * 80)
    start_time = time.time()

    lotto2 = Lotto()
    success = lotto2.load_and_update_data()

    elapsed_time = time.time() - start_time

    if success:
        print(f"\n✓ 성공: {len(lotto2.historical_data)}개 회차 데이터")
        print(f"✓ 소요 시간: {elapsed_time:.2f}초 (CSV 로드)")
        print(f"✓ 데이터 일치 확인: {len(lotto1.historical_data) == len(lotto2.historical_data)}")
    else:
        print("✗ 실패")
        return

    # 테스트 3: 가중치 계산 및 번호 추천
    print("\n\n[테스트 3] 가중치 계산 및 번호 추천")
    print("-" * 80)

    lotto2.calculate_weights()
    top_10 = sorted(lotto2.weights.items(), key=lambda x: x[1], reverse=True)[:10]

    print("상위 10개 번호:")
    for num, weight in top_10:
        print(f"  번호 {num:2d}: {weight:.4f}")

    print("\n추천 번호 (3세트):")
    for i in range(3):
        numbers = lotto2.lotto_num_generator([])
        print(f"  세트 {i+1}: {numbers}")

    print("\n" + "=" * 80)
    print("✓ 모든 테스트 완료!")
    print("=" * 80)

if __name__ == '__main__':
    test_csv_caching()
