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
    """Asks a busy server again, three times in all. Every other answer, and any wrong byte, still ends the download."""

    def __init__(self, opener=None, sleep=time.sleep):
        self.opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)
        self.sleep = sleep
        self.waits = list(WAITS)

    def open(self, request, timeout):
        while True:
            try:
                return self.opener.open(request, timeout=timeout)
            except OSError as error:  # urllib's own errors, and connections that drop before an answer
                answered = isinstance(error, urllib.error.HTTPError) and error.code != 429 and error.code < 500
                if answered or not self.waits:
                    raise
                wait = self.waits.pop(0)
                print(f"font server: {error}; asking again in {wait} s", file=sys.stderr)
            self.sleep(wait)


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
