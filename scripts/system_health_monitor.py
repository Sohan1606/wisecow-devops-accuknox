#!/usr/bin/env python3
"""Collect Linux host health metrics using only the Python standard library."""
import argparse
import datetime
import os
import subprocess
import time


def cpu_percent(sleep=time.sleep):
    def read():
        with open('/proc/stat', encoding='ascii') as stream:
            fields = stream.readline().split()
        if not fields or fields[0] != 'cpu' or len(fields) < 9:
            raise ValueError('invalid /proc/stat cpu line')
        values = [int(value) for value in fields[1:]]
        return sum(values), values[3]
    total1, idle1 = read()
    sleep(1.0)
    total2, idle2 = read()
    delta_total, delta_idle = total2 - total1, idle2 - idle1
    if delta_total <= 0:
        raise ValueError('non-positive CPU counter delta')
    return 100.0 * (delta_total - delta_idle) / delta_total


def memory_percent():
    values = {}
    with open('/proc/meminfo', encoding='ascii') as stream:
        for line in stream:
            key, raw = line.split(':', 1)
            if key in ('MemTotal', 'MemAvailable'):
                values[key] = int(raw.split()[0])
    total, available = values['MemTotal'], values['MemAvailable']
    if total <= 0:
        raise ValueError('invalid MemTotal')
    return 100.0 * (total - available) / total


def disk_percent():
    stats = os.statvfs('/')
    total = stats.f_blocks * stats.f_frsize
    free = stats.f_bavail * stats.f_frsize
    if total <= 0:
        raise ValueError('invalid filesystem size')
    return 100.0 * (total - free) / total


def process_count():
    try:
        with os.scandir('/proc') as entries:
            return sum(1 for entry in entries if entry.name.isdecimal())
    except OSError:
        return max(0, len(subprocess.check_output(['ps', 'aux'], text=True).splitlines()) - 1)


def report(log_path, metrics, thresholds):
    now = datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S')
    lines = []
    for name, value in metrics.items():
        limit = thresholds[name]
        alert = value > limit
        if name == 'Process':
            line = f"{now} [{('ALERT' if alert else 'OK')}] {name} {value} (threshold: {limit})"
        else:
            line = f"{now} [{('ALERT' if alert else 'OK')}] {name} {value:.1f}% (threshold: {limit:.1f}%)"
        lines.append(line)
    with open(log_path, 'a', encoding='utf-8') as log:
        for line in lines:
            print(line)
            log.write(line + '\n')
    return any(metrics[name] > thresholds[name] for name in metrics)


def collect():
    return {'CPU': cpu_percent(), 'Memory': memory_percent(), 'Disk': disk_percent(), 'Process': process_count()}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--cpu', type=float, default=80.0, help='CPU alert threshold %%')
    parser.add_argument('--mem', type=float, default=80.0, help='Memory alert threshold %%')
    parser.add_argument('--disk', type=float, default=80.0, help='Disk alert threshold %%')
    parser.add_argument('--procs', type=int, default=300, help='Process count alert threshold')
    parser.add_argument('--log', default='system_health.log')
    parser.add_argument('--interval', type=int, default=0, help='Run once if 0, else loop every N seconds')
    args = parser.parse_args(argv)
    limits = {'CPU': args.cpu, 'Memory': args.mem, 'Disk': args.disk, 'Process': args.procs}
    if args.interval < 0:
        parser.error('--interval must be >= 0')
    try:
        while True:
            if report(args.log, collect(), limits):
                if not args.interval:
                    return 1
            if not args.interval:
                return 0
            time.sleep(args.interval)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(f'ERROR: {exc}')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
