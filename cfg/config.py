#!/usr/bin/python
# -*- coding:utf-8 -*-

class SFTPConfig(object):
    host = '10.122.64.43'
    username = 'minds'
    passwd = 'msl1234~'
    logger_name = 'paramiko_test'
    log_dir_path = '/home/bebe/test/study/Logs/sftp_test'
    log_file_name = 'sftp_test.log'
    log_level = 'info'

class MYConfig(object):
    host = '10.122.64.43'

class DELConfig(object):
    logger_name = 'DELETE_FILE'
    log_dir_path = '/home/jamong/test/study/Logs/delete_file'
    log_file_name = 'delete_file.log'
    backup_count = 10
    log_level = 'info'
    target_directory_list = [
        {
            dir_path: '/hccc/files/prd',
            mtn_period: 90
        }
    ]
