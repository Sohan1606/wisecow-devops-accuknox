import io
import logging
import socket
import tempfile
import unittest
import urllib.error
from unittest import mock

from scripts import app_health_checker as checker


class Response:
    def __init__(self, status): self.status = status
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def getcode(self): return self.status


class CheckerTests(unittest.TestCase):
    def setUp(self):
        self.logger = logging.getLogger('test_checker')
        self.logger.handlers.clear()
        self.logger.addHandler(logging.NullHandler())

    def check(self, status):
        with mock.patch('urllib.request.OpenerDirector.open', return_value=Response(status)):
            return checker.check_url('http://example.test', retries=0, logger=self.logger, sleep=lambda _: None)

    def test_http_200_is_up(self): self.assertTrue(self.check(200))
    def test_http_201_is_up(self): self.assertTrue(self.check(201))
    def test_http_500_is_down(self): self.assertFalse(self.check(500))
    def test_http_404_is_down(self): self.assertFalse(self.check(404))

    def test_connection_error_is_down(self):
        with mock.patch('urllib.request.OpenerDirector.open', side_effect=urllib.error.URLError('offline')):
            self.assertFalse(checker.check_url('http://example.test', retries=0, logger=self.logger, sleep=lambda _: None))

    def test_timeout_is_down(self):
        with mock.patch('urllib.request.OpenerDirector.open', side_effect=socket.timeout('timed out')):
            self.assertFalse(checker.check_url('http://example.test', retries=0, logger=self.logger, sleep=lambda _: None))

    def test_retry_logic(self):
        with mock.patch('urllib.request.OpenerDirector.open', side_effect=[urllib.error.URLError('offline'), urllib.error.URLError('offline'), Response(200)]) as opened:
            self.assertTrue(checker.check_url('http://example.test', retries=2, logger=self.logger, sleep=lambda _: None))
            self.assertEqual(opened.call_count, 3)

    def test_exit_code_all_up(self):
        with tempfile.TemporaryDirectory() as temp_dir, mock.patch.object(checker, 'run_checks', return_value=True):
            log_path = f'{temp_dir}/app.log'
            self.assertEqual(checker.main(['--url', 'http://a', 'http://b', '--log', log_path]), 0)

    def test_exit_code_any_down(self):
        with tempfile.TemporaryDirectory() as temp_dir, mock.patch.object(checker, 'run_checks', return_value=False):
            log_path = f'{temp_dir}/app.log'
            self.assertEqual(checker.main(['--url', 'http://a', '--url', 'http://b', '--log', log_path]), 1)


if __name__ == '__main__':
    unittest.main()
