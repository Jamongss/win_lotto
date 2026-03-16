#!/usr/bin/python
# -*- coding:utf-8 -*-

"""program"""
__author__ = "Jamong"
__date__ = "creation: 2022-05-27, update: 2025-02-01"
__version__ = "2.0"

###########
# imports #
###########
import os
import sys
import traceback
import requests
import json
import csv
from random import sample, choices
from collections import Counter, defaultdict
from datetime import datetime
from cfg import config
from lib import logger

###########
# options #
###########
#reload(sys)
#sys.setdefaultencoding("utf-8")

#########
# class #
#########
class Lotto(object):
    def __init__(self):
        # Set logger
        self.log = logger.get_timed_rotating_logger(
            logger_name=config.LottoConfig.logger_name,
            log_dir_path=os.path.join(os.path.dirname(os.path.abspath(__file__)), config.LottoConfig.log_dir_path),
            log_file_name=config.LottoConfig.log_file_name,
            backup_count=config.LottoConfig.backup_count,
            log_level=config.LottoConfig.log_level
        )
        self.exit_list = ['0', 'exit', 'quit', 'bye', 'q']
        self.auto_str = 'AUTO'
        self.api_url = "https://www.dhlottery.co.kr/common.do?method=getLottoNumber&drwNo={}"
        self.historical_data = []
        self.weights = {}

        # CSV 파일 경로 설정
        self.data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), config.LottoConfig.data_dir_path)
        self.data_file = os.path.join(self.data_dir, config.LottoConfig.data_file_name)

        # 데이터 디렉토리 생성
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
            self.log.info(f"데이터 디렉토리 생성: {self.data_dir}")

    def save_to_csv(self):
        """
        역대 당첨번호 데이터를 CSV 파일로 저장합니다.
        """
        try:
            with open(self.data_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                # 헤더 작성
                writer.writerow(['round', 'num1', 'num2', 'num3', 'num4', 'num5', 'num6', 'bonus', 'date'])

                # 데이터 작성
                for entry in self.historical_data:
                    row = [
                        entry['round'],
                        entry['numbers'][0],
                        entry['numbers'][1],
                        entry['numbers'][2],
                        entry['numbers'][3],
                        entry['numbers'][4],
                        entry['numbers'][5],
                        entry['bonus'],
                        entry['date']
                    ]
                    writer.writerow(row)

            self.log.info(f"CSV 파일 저장 완료: {self.data_file} ({len(self.historical_data)}개 회차)")
            return True
        except Exception as e:
            self.log.error(f"CSV 파일 저장 실패: {str(e)}")
            return False

    def load_from_csv(self):
        """
        CSV 파일에서 역대 당첨번호 데이터를 로드합니다.
        """
        try:
            if not os.path.exists(self.data_file):
                self.log.info("CSV 파일이 존재하지 않습니다. 새로 생성합니다.")
                return False

            self.historical_data = []
            with open(self.data_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    self.historical_data.append({
                        'round': int(row['round']),
                        'numbers': [
                            int(row['num1']),
                            int(row['num2']),
                            int(row['num3']),
                            int(row['num4']),
                            int(row['num5']),
                            int(row['num6'])
                        ],
                        'bonus': int(row['bonus']),
                        'date': row['date']
                    })

            self.log.info(f"CSV 파일 로드 완료: {len(self.historical_data)}개 회차")
            return True
        except Exception as e:
            self.log.error(f"CSV 파일 로드 실패: {str(e)}")
            return False

    def get_last_saved_round(self):
        """
        CSV 파일에 저장된 마지막 회차 번호를 반환합니다.
        """
        if self.historical_data:
            return self.historical_data[-1]['round']
        return 0

    def load_and_update_data(self):
        """
        CSV 파일에서 데이터를 로드하고, 새로운 회차가 있으면 업데이트합니다.
        """
        try:
            # 1. CSV 파일에서 기존 데이터 로드
            csv_exists = self.load_from_csv()

            # 2. 최신 회차 확인
            latest_round = self.get_latest_round()
            if latest_round is None:
                self.log.warning("최신 회차를 확인할 수 없습니다.")
                return len(self.historical_data) > 0

            last_saved_round = self.get_last_saved_round()

            # 3. 업데이트가 필요한지 확인
            if csv_exists and last_saved_round >= latest_round:
                self.log.info(f"데이터가 최신 상태입니다. (저장된 회차: {last_saved_round}, 최신 회차: {latest_round})")
                return True

            # 4. 새로운 회차 데이터 수집
            if csv_exists:
                start_round = last_saved_round + 1
                print(f"\n새로운 회차 발견! {start_round}회차 ~ {latest_round}회차 업데이트 중...")
                self.log.info(f"증분 업데이트: {start_round}회차 ~ {latest_round}회차")
            else:
                start_round = 1
                if config.LottoConfig.use_all_rounds:
                    print(f"\n전체 역대 당첨번호 수집 중... (1회차 ~ {latest_round}회차)")
                    self.log.info(f"전체 데이터 수집: 1회차 ~ {latest_round}회차")
                else:
                    rounds = config.LottoConfig.recent_rounds
                    start_round = max(1, latest_round - rounds + 1)
                    print(f"\n최근 {rounds}회차 데이터 수집 중... ({start_round}회차 ~ {latest_round}회차)")
                    self.log.info(f"최근 데이터 수집: {start_round}회차 ~ {latest_round}회차")

            # 5. API에서 새로운 데이터 수집
            new_data_count = self.fetch_new_rounds(start_round, latest_round)

            if new_data_count > 0:
                # 6. CSV 파일 업데이트
                self.save_to_csv()
                print(f"✓ {new_data_count}개 회차 추가/업데이트 완료")

            return True

        except Exception as e:
            self.log.error(f"데이터 로드/업데이트 실패: {str(e)}")
            return False

    def fetch_new_rounds(self, start_round, end_round):
        """
        지정된 범위의 회차 데이터를 API에서 가져옵니다.
        """
        new_data_count = 0
        total_rounds = end_round - start_round + 1

        for idx, round_num in enumerate(range(start_round, end_round + 1), 1):
            try:
                response = requests.get(self.api_url.format(round_num), timeout=config.LottoConfig.api_timeout)
                if response.status_code == 200:
                    data = response.json()
                    if data.get('returnValue') == 'success':
                        winning_numbers = [
                            data[f'drwtNo{i}'] for i in range(1, 7)
                        ]
                        bonus_number = data['bnusNo']
                        self.historical_data.append({
                            'round': round_num,
                            'numbers': winning_numbers,
                            'bonus': bonus_number,
                            'date': data.get('drwNoDate', '')
                        })
                        new_data_count += 1

                # 진행 상황 표시 (매 100회차마다 또는 10회차 이하일 때는 매번)
                if total_rounds <= 10 or idx % 100 == 0 or idx == total_rounds:
                    progress = (idx / total_rounds) * 100
                    print(f"  진행 중... {idx}/{total_rounds} ({progress:.1f}%)")

            except Exception as e:
                self.log.warning(f"회차 {round_num} 데이터 수집 실패: {str(e)}")
                continue

        return new_data_count

    def get_latest_round(self):
        """
        이진 탐색을 사용하여 최신 회차 번호를 효율적으로 확인합니다.
        현재 날짜를 기반으로 최대 회차를 동적으로 계산하여 영구적으로 사용 가능합니다.
        """
        try:
            # 로또 시작일: 2002년 12월 7일 (1회차)
            lotto_start_date = datetime(2002, 12, 7)
            current_date = datetime.now()

            # 경과 일수 계산
            days_elapsed = (current_date - lotto_start_date).days

            # 주 1회 추첨이므로 경과 주수 계산 (1주 = 7일)
            weeks_elapsed = days_elapsed // 7

            # 최대 회차 = 경과 주수 + 여유분 (혹시 모를 추가 추첨 대비)
            max_round = weeks_elapsed + 100
            min_round = 1
            latest_valid_round = None

            self.log.debug(f"이진 탐색 범위: {min_round} ~ {max_round} (경과 주수: {weeks_elapsed})")

            while min_round <= max_round:
                mid_round = (min_round + max_round) // 2

                try:
                    response = requests.get(self.api_url.format(mid_round), timeout=config.LottoConfig.api_timeout)
                    if response.status_code == 200:
                        data = response.json()
                        if data.get('returnValue') == 'success':
                            # 유효한 회차 발견 - 더 높은 회차가 있는지 확인
                            latest_valid_round = mid_round
                            min_round = mid_round + 1
                            self.log.debug(f"회차 {mid_round} 존재 - 상위 범위 탐색")
                        else:
                            # 무효한 회차 - 더 낮은 회차 확인
                            max_round = mid_round - 1
                            self.log.debug(f"회차 {mid_round} 없음 - 하위 범위 탐색")
                    else:
                        # API 오류 - 더 낮은 회차 확인
                        max_round = mid_round - 1
                except Exception as e:
                    self.log.warning(f"회차 {mid_round} 확인 중 오류: {str(e)}")
                    max_round = mid_round - 1

            if latest_valid_round:
                self.log.info(f"최신 회차 발견: {latest_valid_round}")
            return latest_valid_round
        except Exception as e:
            self.log.error(f"최신 회차 확인 실패: {str(e)}")
            return None

    def calculate_weights(self):
        """
        과거 데이터를 기반으로 각 번호의 가중치를 계산합니다.
        - 출현 빈도
        - 최근 출현 (최근 회차일수록 높은 가중치)
        - 연속 번호 패턴
        """
        if not self.historical_data:
            self.log.warning("과거 데이터가 없습니다.")
            return

        # 1. 출현 빈도 계산
        all_numbers = []
        for entry in self.historical_data:
            all_numbers.extend(entry['numbers'])

        frequency = Counter(all_numbers)

        # 2. 최근성 가중치 계산 (최근 회차일수록 높은 가중치)
        recency_weight = defaultdict(float)
        total_rounds = len(self.historical_data)
        for idx, entry in enumerate(self.historical_data):
            # 최근 회차일수록 높은 가중치 (지수 함수 사용)
            weight = (idx + 1) / total_rounds
            for num in entry['numbers']:
                recency_weight[num] += weight

        # 3. 최종 가중치 계산 (빈도 + 최근성)
        self.weights = {}
        for num in range(1, 46):
            freq_score = frequency.get(num, 0) / len(self.historical_data)
            recency_score = recency_weight.get(num, 0) / total_rounds

            # 가중치 = 빈도(60%) + 최근성(40%)
            self.weights[num] = (freq_score * 0.6) + (recency_score * 0.4)

        self.log.info("가중치 계산 완료")

        # 상위 10개 번호 로깅
        top_numbers = sorted(self.weights.items(), key=lambda x: x[1], reverse=True)[:10]
        self.log.info(f"가중치 상위 10개 번호: {top_numbers}")

    def receiving_input(self):
        # lotto_num = list(map(int, raw_input("번호를 입력해 주세요 (종료하려면 0을 입력해 주세요) : ").split()))
        input_list = input("번호를 입력해 주세요: ").strip().split(' ')
        print('')
        for value in input_list:
            if value in self.exit_list:
                print("#########################################################################")
                print("#                         프로그램을 종료합니다                         #")
                print("#########################################################################\n")
                sys.exit(0)
            elif value.upper() == self.auto_str or value == '':
                input_list = []
        # 결과 값 return
        return input_list

    @staticmethod
    def check_num(num_list):
        try:
            invalid_num = list()
            idx = 0
            for _ in range(0, len(num_list)):
                if num_list[idx] < 0 or num_list[idx] > 45:
                    invalid_num.append(num_list[idx])
                    del num_list[idx]
                else:
                    idx += 1
            invalid_num.sort()
            return num_list, invalid_num
        except Exception:
            err_str = traceback.format_exc()
            print(err_str)

    def weighted_sample_without_replacement(self, population, weights, k):
        """
        가중치 기반으로 중복 없이 k개의 샘플을 선택합니다.
        """
        selected = []
        pop = list(population)
        wts = list(weights)

        for _ in range(k):
            if not pop:
                break
            # 가중치 기반으로 1개 선택
            chosen = choices(pop, weights=wts, k=1)[0]
            idx = pop.index(chosen)

            # 선택된 항목 추가 및 제거
            selected.append(chosen)
            pop.pop(idx)
            wts.pop(idx)

        return selected

    def lotto_num_generator(self, num_list):
        """
        역대 당첨번호를 분석하여 확률이 높은 번호를 추천합니다.
        - 수동 입력 번호는 유지
        - 나머지는 가중치 기반으로 자동 선택
        - 결과는 오름차순으로 정렬
        """
        # 1~45 이외의 숫자 제거
        re_num_list, invalid_num = self.check_num(num_list)
        if len(invalid_num) > 0:
            print("$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$")
            print("$        유효 하지 않은 숫자를 제외하고 행운의 번호를 생성합니다.       $")
            print('$\t\t---> {0}'.format(invalid_num))
            print("$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$\n")

        # 입력된 번호를 제외한 사용 가능한 번호 목록
        valid_num_set = set(range(1, 46))
        available_numbers = list(valid_num_set - set(re_num_list))

        # 필요한 추가 번호 개수 계산
        remaining_count = 6 - len(re_num_list)

        if remaining_count <= 0:
            # 이미 6개 이상 입력된 경우
            lotto_num = re_num_list[:6]
        elif self.weights:
            # 가중치가 있는 경우: 역대 당첨번호 분석 기반 추천
            # 사용 가능한 번호들의 가중치 추출
            available_weights = [self.weights.get(num, 0.001) for num in available_numbers]

            # 가중치 기반으로 중복 없이 선택
            selected = self.weighted_sample_without_replacement(
                available_numbers,
                available_weights,
                remaining_count
            )

            # 입력 번호 + 선택된 번호
            lotto_num = re_num_list + selected

            # 로그 출력
            if len(re_num_list) > 0:
                self.log.info(f"수동 입력: {re_num_list}, 가중치 기반 추천: {selected}")
            else:
                self.log.info(f"완전 자동 (가중치 기반): {selected}")
        else:
            # 가중치가 없는 경우: 기존 랜덤 방식
            selected = sample(available_numbers, remaining_count)
            lotto_num = re_num_list + selected
            self.log.warning("가중치 없음 - 랜덤 방식 사용")

        # 최종 검증
        if len(lotto_num) != 6:
            raise Exception(f'Error: 생성된 번호 개수가 {len(lotto_num)}개입니다 (6개 필요)')

        # 낮은 숫자부터 순차적으로 정렬
        lotto_num.sort()
        return lotto_num

    def run(self):
        # conf = config.LottoConfig
        self.log.info("[START] Lotto number generator ...\n")
        print("#########################################################################")
        print('#                    로또 번호 추천 시스템 v2.0                         #')
        print("#########################################################################\n")

        # 역대 당첨 번호 데이터 로드 및 업데이트
        print("역대 당첨번호 데이터 확인 중...")

        if self.load_and_update_data():
            print(f"\n✓ 총 {len(self.historical_data)}개 회차 데이터 준비 완료")
            self.calculate_weights()
            print("✓ 가중치 계산 완료\n")

            # 가중치 상위 번호 표시
            top_numbers = sorted(self.weights.items(), key=lambda x: x[1], reverse=True)[:10]
            print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            print("추천 가중치 상위 10개 번호:")
            for num, weight in top_numbers:
                print(f"  번호 {num:2d}: {weight:.4f}")
            print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
        else:
            print("⚠ 데이터 수집 실패. 기본 랜덤 모드로 실행합니다.\n")

        print("#########################################################################")
        print('#                6개 자동 선택 Command: AUTO, Auto, auto                #')
        print('#               프로그램 종료 Command: exit, bye, quit, q               #')
        print('#                       중복 값은 제거됩니다.                           #')
        print("#########################################################################\n")
        while True:
            try:
                # 입력 값 받기
                input_list = self.receiving_input()
                # 중복 값 제거, string -> int 변환
                num_list = list(map(int, set(input_list)))
                # 입력 된 수의 개수 확인
                if len(num_list) > 6:
                    print("XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX")
                    print("X                      6개 까지만 입력 가능합니다.                      X")
                    print("XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX\n")
                    continue
                # 유효 숫자 확인 및 난수 생성
                lotto_num = self.lotto_num_generator(num_list)
                # Logging
                self.log.info("행운의 숫자: {}".format(lotto_num))
                print('')
            except KeyboardInterrupt:
                print("\n\n사용자 강제 종료 ..\n")
                sys.exit(0)
            except ValueError:
                print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
                print("@        숫자가 아닌 문자가 포함되어 있습니다. 다시 입력해 주세요.      @")
                print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@\n")
                pass
            except Exception:
                print(traceback.format_exc())
                pass


########
# main #
########
if __name__ == '__main__':
    lotto = Lotto()
    lotto.run()
