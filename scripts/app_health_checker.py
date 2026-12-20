#!/usr/bin/env python3
"""Check one or more HTTP(S) endpoints using urllib only."""
import argparse
import datetime
import http.client
import logging
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def check_url(url, timeout=10, retries=3, insecure=False, logger=None, sleep=time.sleep):
    logger = logger or logging.getLogger('app_health')
    handlers = [NoRedirect()]
    if url.lower().startswith('https://'):
        context = ssl.create_default_context()
        if insecure:
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
        handlers.append(urllib.request.HTTPSHandler(context=context))
    opener = urllib.request.build_opener(*handlers)
    for attempt in range(retries + 1):
        started = time.monotonic()
        status = None
        error = None
        try:
            with opener.open(url, timeout=timeout) as response:
                status = response.getcode()
            up = 200 <= status < 300
            error = None if up else f'HTTP {status}'
        except urllib.error.HTTPError as exc:
            status = exc.code
            up = False
            error = f'HTTP {status}'
        except (urllib.error.URLError, socket.timeout, ssl.SSLError, ConnectionResetError, OSError, http.client.HTTPException) as exc:
            up = False
            reason = getattr(exc, 'reason', exc)
            error = f'Connection error: {reason}'
        elapsed = time.monotonic() - started
        if up:
            logger.info('[UP]   %s (HTTP %s, %.3fs)', url, status, elapsed)
            return True
        if attempt < retries:
            logger.warning('[RETRY] %s attempt %d/%d: %s', url, attempt + 1, retries, error)
            sleep(1)
        else:
            logger.error('[DOWN] %s (%s, %.3fs)', url, error, elapsed)
    return False


def make_logger(path):
    logger = logging.getLogger('app_health')
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    formatter = logging.Formatter('%(asctime)s %(message)s', '%Y-%m-%dT%H:%M:%S')
    for handler in (logging.StreamHandler(sys.stdout), logging.FileHandler(path, encoding='utf-8')):
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger


def run_checks(urls, timeout=10, retries=3, insecure=False, logger=None, sleep=time.sleep):
    return all(check_url(url, timeout, retries, insecure, logger, sleep) for url in urls)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', nargs='+', action='append', required=True)
    parser.add_argument('--timeout', type=int, default=10, help='Request timeout in seconds')
    parser.add_argument('--retries', type=int, default=3, help='Number of retries before marking DOWN')
    parser.add_argument('--interval', type=int, default=0, help='Run once if 0, else loop every N seconds')
    parser.add_argument('--log', default='app_health.log')
    parser.add_argument('--insecure', action='store_true', help='Disable TLS verification')
    args = parser.parse_args(argv)
    if args.timeout <= 0 or args.retries < 0 or args.interval < 0:
        parser.error('timeout must be positive; retries and interval must be non-negative')
    logger = make_logger(args.log)
    urls = [url for group in args.url for url in group]
    while True:
        all_up = run_checks(urls, args.timeout, args.retries, args.insecure, logger)
        if not args.interval:
            result = 0 if all_up else 1
            for handler in logger.handlers:
                handler.flush()
                handler.close()
            logger.handlers.clear()
            return result
        time.sleep(args.interval)


if __name__ == '__main__':
    raise SystemExit(main())
