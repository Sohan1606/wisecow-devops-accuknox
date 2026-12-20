import io
import os
import tempfile
from pathlib import Path
import unittest
from types import SimpleNamespace
from unittest import mock

from scripts import system_health_monitor as monitor


class MonitorTests(unittest.TestCase):
    def test_cpu_above_threshold(self):
        reads = iter(['cpu 0 0 0 10 0 0 0 0\n', 'cpu 0 0 0 11 0 0 0 9\n'])
        with mock.patch('builtins.open', side_effect=lambda *a, **k: io.StringIO(next(reads))), mock.patch.object(monitor.time, 'sleep'):
            self.assertAlmostEqual(monitor.cpu_percent(), 90.0)

    def test_cpu_below_threshold(self):
        reads = iter(['cpu 0 0 0 10 0 0 0 0\n', 'cpu 0 0 0 19 0 0 0 1\n'])
        with mock.patch('builtins.open', side_effect=lambda *a, **k: io.StringIO(next(reads))), mock.patch.object(monitor.time, 'sleep'):
            self.assertAlmostEqual(monitor.cpu_percent(), 10.0)

    def test_memory_above_threshold(self):
        data = 'MemTotal: 8388608 kB\nMemAvailable: 524288 kB\n'
        with mock.patch('builtins.open', return_value=io.StringIO(data)):
            self.assertGreater(monitor.memory_percent(), 80)

    def test_memory_below_threshold(self):
        data = 'MemTotal: 8388608 kB\nMemAvailable: 7340032 kB\n'
        with mock.patch('builtins.open', return_value=io.StringIO(data)):
            self.assertLess(monitor.memory_percent(), 20)

    def test_disk_above_threshold(self):
        with mock.patch.object(monitor.os, 'statvfs', return_value=SimpleNamespace(f_blocks=100, f_bavail=5, f_frsize=1), create=True):
            self.assertAlmostEqual(monitor.disk_percent(), 95)

    def test_disk_below_threshold(self):
        with mock.patch.object(monitor.os, 'statvfs', return_value=SimpleNamespace(f_blocks=100, f_bavail=80, f_frsize=1), create=True):
            self.assertAlmostEqual(monitor.disk_percent(), 20)

    def test_process_count_above_threshold(self):
        class Entries:
            def __enter__(self): return iter([SimpleNamespace(name=str(i)) for i in range(400)] + [SimpleNamespace(name='cpu')])
            def __exit__(self, *args): return False
        with mock.patch.object(monitor.os, 'scandir', return_value=Entries()):
            self.assertEqual(monitor.process_count(), 400)

    def test_log_format(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / 'system.log'
            with mock.patch('builtins.print') as output:
                monitor.report(str(target), {'CPU': 95.0}, {'CPU': 80.0})
            output.assert_called_once()
            self.assertRegex(output.call_args.args[0], r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d \[ALERT\] CPU')


if __name__ == '__main__':
    unittest.main()
