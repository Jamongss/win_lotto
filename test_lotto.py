#!/usr/bin/python
# -*- coding:utf-8 -*-

"""Test script for lotto.py"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lotto import Lotto

def test_lotto():
    print("로또 번호 추천 시스템 테스트\n")

    # Lotto 인스턴스 생성
    lotto = Lotto()

    # API 데이터 수집 테스트
    print("1. API 데이터 수집 테스트...")
    success = lotto.fetch_lotto_data(recent_rounds=10)  # 테스트를 위해 10회차만
    if success:
        print(f"   ✓ 성공: {len(lotto.historical_data)}개 회차 데이터 수집")
        print(f"   최신 회차: {lotto.historical_data[-1]['round']}")
        print(f"   당첨 번호: {lotto.historical_data[-1]['numbers']}")
    else:
        print("   ✗ 실패: 데이터 수집 실패")
        return

    print()

    # 가중치 계산 테스트
    print("2. 가중치 계산 테스트...")
    lotto.calculate_weights()
    if lotto.weights:
        print("   ✓ 성공: 가중치 계산 완료")
        top_5 = sorted(lotto.weights.items(), key=lambda x: x[1], reverse=True)[:5]
        print("   상위 5개 번호:")
        for num, weight in top_5:
            print(f"     번호 {num}: {weight:.4f}")
    else:
        print("   ✗ 실패: 가중치 계산 실패")
        return

    print()

    # 번호 생성 테스트
    print("3. 번호 생성 테스트 (역대 당첨번호 분석 기반)...")

    print("   3-1. 완전 자동 (6개 모두 가중치 기반):")
    for i in range(3):
        numbers = lotto.lotto_num_generator([])
        print(f"     세트 {i+1}: {numbers}")

    print("\n   3-2. 수동 1개 입력 (나머지 5개 가중치 기반):")
    for i in range(3):
        numbers = lotto.lotto_num_generator([7])
        print(f"     세트 {i+1}: {numbers}")

    print("\n   3-3. 수동 2개 입력 (나머지 4개 가중치 기반):")
    for i in range(3):
        numbers = lotto.lotto_num_generator([3, 17])
        print(f"     세트 {i+1}: {numbers}")

    print("\n   3-4. 수동 3개 입력 (나머지 3개 가중치 기반):")
    for i in range(3):
        numbers = lotto.lotto_num_generator([1, 7, 13])
        print(f"     세트 {i+1}: {numbers}")

    print("\n   3-5. 수동 4개 입력 (나머지 2개 가중치 기반):")
    for i in range(2):
        numbers = lotto.lotto_num_generator([5, 10, 20, 35])
        print(f"     세트 {i+1}: {numbers}")

    print("\n   3-6. 수동 5개 입력 (나머지 1개 가중치 기반):")
    for i in range(2):
        numbers = lotto.lotto_num_generator([2, 8, 14, 21, 40])
        print(f"     세트 {i+1}: {numbers}")

    print("\n   3-7. 정렬 확인 (낮은 숫자부터 순차적):")
    numbers = lotto.lotto_num_generator([45, 1, 30, 10])
    print(f"     입력: [45, 1, 30, 10]")
    print(f"     결과: {numbers}")
    if numbers == sorted(numbers):
        print("     ✓ 올바르게 정렬됨")
    else:
        print("     ✗ 정렬 오류")

    print("\n✓ 모든 테스트 완료!")

if __name__ == '__main__':
    test_lotto()
