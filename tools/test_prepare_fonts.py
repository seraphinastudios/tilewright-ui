"""Additional preparation regressions; no test makes network requests."""
import contextlib
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import urllib.error

from test_font_pack import fixture, pack

spec = importlib.util.spec_from_file_location("prepare_fonts", Path(__file__).with_name("prepare-fonts.py"))
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)


class Script:
    """Answers each request with the next entry: raises an exception, returns anything else."""

    def __init__(self, *answers):
        self.answers = list(answers)

    def open(self, request, timeout):
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def http(code):
    return urllib.error.HTTPError("https://example.invalid/font", code, "answer", {}, io.BytesIO())


def ask(*answers):
    """The result or the exception, the waits in between, and the answers left over."""
    script, waits = Script(*answers), []
    with contextlib.redirect_stderr(io.StringIO()):
        try:
            result = prepare.PatientOpener(script, waits.append).open("request", 30)
        except Exception as error:
            result = error
    return result, waits, len(script.answers)


class PreparationTests(unittest.TestCase):
    def test_short_download_is_rejected(self):
        class Response(io.BytesIO):
            status = 200

            def geturl(self):
                return self.url

        class ShortRead:
            def open(self, request, timeout):
                response = Response(b"x")
                response.url = request.full_url
                return response

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _, manifest, expected = fixture(root)
            with self.assertRaisesRegex(ValueError, "checksum/size"):
                pack.acquire(root / "download", manifest, expected, ShortRead())

    def test_a_busy_server_is_asked_again(self):
        self.assertEqual(ask(http(503), urllib.error.URLError("reset"), TimeoutError(), "font"), ("font", [5, 15, 45], 0))
        self.assertEqual(ask(http(429), "font"), ("font", [5], 0))

    def test_waiting_ends(self):
        last = http(503)
        self.assertEqual(ask(http(503), http(503), http(503), last, "font"), (last, [5, 15, 45], 1))

    def test_other_failures_are_not_repeated(self):
        for failure in (http(404), http(403), ValueError("font acquisition redirects forbidden")):
            self.assertEqual(ask(failure, "font"), (failure, [], 1))

    def test_command_requires_explicit_source_and_rejects_source_payload(self):
        script = Path(__file__).with_name("prepare-fonts.py")
        for args in (("/tmp/unused-font-destination",), (str(script.parent / "fonts"), "--acquire")):
            result = subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
