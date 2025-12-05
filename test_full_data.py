#!/usr/bin/python
# -*- coding:utf-8 -*-

"""Test script for full historical data collection"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lotto import Lotto

def test_full_data():
    print("전체 역대 당첨번호 수집 테스트\n")

    # Lotto 인스턴스 생성
    lotto = Lotto()

    # 전체 역대 데이터 수집 테스트
    print("1. 전체 역대 데이터 수집 중...")
    success = lotto.fetch_lotto_data()

    if success:
        print(f"\n✓ 성공: {len(lotto.historical_data)}개 회차 데이터 수집")
        print(f"   첫 회차: {lotto.historical_data[0]['round']} - {lotto.historical_data[0]['numbers']}")
        print(f"   최신 회차: {lotto.historical_data[-1]['round']} - {lotto.historical_data[-1]['numbers']}")
    else:
        print("   ✗ 실패: 데이터 수집 실패")
        return

    print()

    # 가중치 계산 테스트
    print("2. 가중치 계산 테스트...")
    lotto.calculate_weights()
    if lotto.weights:
        print("   ✓ 성공: 가중치 계산 완료")
        top_10 = sorted(lotto.weights.items(), key=lambda x: x[1], reverse=True)[:10]
        print("   전체 역대 데이터 기반 상위 10개 번호:")
        for num, weight in top_10:
            print(f"     번호 {num:2d}: {weight:.4f}")
    else:
        print("   ✗ 실패: 가중치 계산 실패")
        return

    print()

    # 번호 생성 테스트
    print("3. 전체 역대 데이터 기반 번호 추천 테스트...")
    for i in range(5):
        numbers = lotto.lotto_num_generator([])
        print(f"   추천 세트 {i+1}: {numbers}")

    print("\n✓ 모든 테스트 완료!")

if __name__ == '__main__':
    test_full_data()
