#!/usr/bin/env python3
"""Prepare the exact OFL font pack outside this repository; never fetch implicitly."""
# Copyright 2026 Seraphina Studios. SPDX-License-Identifier: MIT
import argparse
import json
from pathlib import Path
import sys
import time
import urllib.error
import urllib.request

sys.dont_write_bytecode = True

from font_pack import MAX_MANIFEST, NoRedirect, acquire, copy_pack, read_regular

WAITS = (5, 15, 45)


class PatientOpener:
    """Asks again when the server is busy. Every other failure, and any wrong byte, still ends the download."""

    def __init__(self, opener=None, sleep=time.sleep):
        self.opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)
        self.sleep = sleep

    def open(self, request, timeout):
        for wait in WAITS:
            try:
                return self.opener.open(request, timeout=timeout)
            except urllib.error.HTTPError as error:
                if error.code != 429 and error.code < 500:
                    raise
                reason = f"HTTP {error.code}"
                error.close()
            except (urllib.error.URLError, TimeoutError) as error:
                reason = str(error)
            print(f"font server: {reason}; asking again in {wait} s", file=sys.stderr)
            self.sleep(wait)
        return self.opener.open(request, timeout=timeout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="Absent directory outside the source checkout")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--acquire", action="store_true", help="Explicitly download exact public upstream bytes over HTTPS")
    source.add_argument("--source", type=Path, help="Copy and verify an existing unpacked font pack")
    args = parser.parse_args()
    repository = Path(__file__).resolve().parents[1]
    destination = args.destination.absolute()
    if destination.resolve().is_relative_to(repository):
        parser.error("font payload must be prepared outside the source checkout")
    manifest = read_regular(repository / "tools/unicode-font-pack.json", MAX_MANIFEST)
    if args.acquire:
        record = acquire(destination, manifest, opener=PatientOpener())
    else:
        record = copy_pack(args.source.absolute(), destination, manifest)
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
