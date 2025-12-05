#!/usr/bin/python
# -*- coding:utf-8 -*-

"""가중치와 추천 번호의 일관성 테스트"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lotto import Lotto

def test_weight_consistency():
    print("=" * 80)
    print("가중치 일관성 테스트")
    print("=" * 80)

    # 동일한 데이터로 여러 번 가중치 계산
    print("\n[테스트 1] 가중치 값의 일관성")
    print("-" * 80)

    lotto = Lotto()
    lotto.load_and_update_data()

    # 5번 반복하여 가중치 계산
    weight_results = []
    for i in range(5):
        lotto.calculate_weights()
        top_10 = sorted(lotto.weights.items(), key=lambda x: x[1], reverse=True)[:10]
        weight_results.append(top_10)

        print(f"\n{i+1}번째 가중치 계산 결과:")
        for num, weight in top_10[:5]:
            print(f"  번호 {num:2d}: {weight:.6f}")

    # 가중치 값이 모두 동일한지 확인
    all_same = all(weight_results[0] == result for result in weight_results[1:])
    print(f"\n가중치 값 일관성: {'✓ 모두 동일' if all_same else '✗ 다름'}")

    # 추천 번호 생성
    print("\n\n[테스트 2] 추천 번호의 다양성 (가중치 기반 확률적 선택)")
    print("-" * 80)

    lotto.calculate_weights()

    print("\n동일한 가중치로 10번 번호 추천:")
    for i in range(10):
        numbers = lotto.lotto_num_generator([])
        print(f"  추천 {i+1:2d}: {numbers}")

    # 가중치 상위 번호가 얼마나 자주 선택되는지 확인
    print("\n\n[테스트 3] 가중치 상위 번호 출현 빈도")
    print("-" * 80)

    top_numbers = [num for num, _ in sorted(lotto.weights.items(), key=lambda x: x[1], reverse=True)[:10]]
    print(f"가중치 상위 10개 번호: {top_numbers}")

    # 100번 추천하여 통계 수집
    from collections import Counter
    all_recommended = []
    for _ in range(100):
        numbers = lotto.lotto_num_generator([])
        all_recommended.extend(numbers)

    counter = Counter(all_recommended)
    most_common = counter.most_common(10)

    print(f"\n100번 추천에서 가장 많이 선택된 번호:")
    for num, count in most_common:
        in_top_10 = "★" if num in top_numbers else " "
        print(f"  {in_top_10} 번호 {num:2d}: {count}회 ({count/6:.1f}%)")

    print("\n★ = 가중치 상위 10개 번호")
    print("\n=> 가중치가 높은 번호가 더 자주 선택되지만, 매번 다양한 조합이 생성됩니다.")

    print("\n" + "=" * 80)

if __name__ == '__main__':
    test_weight_consistency()
