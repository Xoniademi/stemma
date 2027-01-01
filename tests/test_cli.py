import json
from pathlib import Path
import subprocess
import sys
import unittest


def invoke(args, data):
    # In CI use the same isolated installed wheel as the parent interpreter.
    flags = ["-I"] if sys.flags.isolated else []
    return subprocess.run([sys.executable, *flags, "-m", "stemma_cti", *args],
                          input=data, capture_output=True, timeout=15)


class Command(unittest.TestCase):
    def test_example_statuses(self):
        data = Path("examples/echo.json").read_bytes()
        for code, args in [(0, ['--at', '30']), (3, ['--at', '60']), (3, ['--at', '30', '--remove', 'g:desk'])]:
            result = invoke(args, data)
            self.assertEqual(result.returncode, code)
            self.assertFalse(result.stderr)
            if "--fixture" in args:
                self.assertEqual(invoke([], result.stdout).stdout, invoke([], data).stdout)
            else:
                self.assertIsInstance(json.loads(result.stdout), dict)

    def test_reject(self):
        for invalid in (b'{"PRIVATE":0,"PRIVATE":1}', b'null', b'123', b'NaN',
                        b'\xff', b'[{}]', b'['*3000+b']'*3000, b'{"x":1e100000}', b''):
            result = invoke(['--at', '30'], invalid)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(result.stdout)
            self.assertNotIn(b"PRIVATE", result.stderr)
            self.assertNotIn(b"Traceback", result.stderr)
