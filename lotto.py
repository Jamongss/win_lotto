#!/usr/bin/python
# -*- coding:utf-8 -*-

"""program"""
__author__ = "Jamong"
__date__ = "creation: 2022-05-27, update: 2025-02-01"
__version__ = "1.2"

###########
# imports #
###########
import sys
import traceback
from random import sample
from cfg import config
from lib import logger

###########
# options #
###########
reload(sys)
sys.setdefaultencoding("utf-8")

#########
# class #
#########
class Lotto(object):
    def __init__(self):
        # Set logger
        self.log = logger.get_timed_rotating_logger(
            logger_name=config.LottoConfig.logger_name,
            log_dir_path=config.LottoConfig.jamong_pro_log_dir_path,
            # log_dir_path=config.LottoConfig.home_jamong_log_dir_path,
            log_file_name=config.LottoConfig.log_file_name,
            backup_count=config.LottoConfig.backup_count,
            log_level=config.LottoConfig.log_level
        )
        self.exit_list = ['0', 'exit', 'quit', 'bye']
        self.auto_str = 'AUTO'

    def receiving_input(self):
        # lotto_num = list(map(int, raw_input("번호를 입력해 주세요 (종료하려면 0을 입력해 주세요) : ").split()))
        input_list = raw_input("번호를 입력해 주세요: ").strip().split(' ')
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

    def lotto_num_generator(self, num_list):
        # 1~45 이외의 숫자 제거
        re_num_list, invalid_num = self.check_num(num_list)
        if len(invalid_num) > 0:
            print("$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$")
            print("$        유효 하지 않은 숫자를 제외하고 행운의 번호를 생성합니다.       $")
            print('$\t\t---> {0}'.format(invalid_num))
            print("$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$\n")
        # 입력 값 중복 확인
        valid_num_set = set(range(1, 46))
        rand_target_list = list(valid_num_set - set(re_num_list))
        # 1~45 숫자 중 입력된 값 제외한 난수 발생
        lotto_num = list(set(re_num_list + sample(rand_target_list, 6 - len(re_num_list))))
        if len(lotto_num) is not 6:
            raise Exception('Error result range')
        # 결과 값 정렬
        lotto_num.sort()
        return lotto_num

    def run(self):
        # conf = config.LottoConfig
        self.log.info("[START] Lotto number generator ...\n")
        print("#########################################################################")
        print('#                6개 자동 선택 Command: AUTO, Auto, auto                #')
        print('#               프로그램 종료 Command: 0, exit, quit, bye               #')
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
                print("@        숫자가 아닌 문자가 포함되어 있습니다. 다시 입력해 주세요.       @")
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
