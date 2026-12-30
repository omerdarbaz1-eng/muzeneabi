import socket
import ssl
import unittest
import urllib.error
from audit_museums import classify_error

class SourceErrorTests(unittest.TestCase):
    def test_http_statuses(self):
        for code in (403, 404, 429, 503):
            with self.subTest(code=code):
                self.assertEqual(classify_error(urllib.error.HTTPError(
                    'https://example.org', code, 'error', {}, None)), f'http-{code}')

    def test_wrapped_errors(self):
        for error, expected in [
            (TimeoutError(), 'timeout'),
            (socket.gaierror(), 'dns-error'),
            (ssl.SSLError(), 'tls-error'),
            (ConnectionRefusedError(), 'connection-error'),
        ]:
            with self.subTest(expected=expected):
                self.assertEqual(classify_error(urllib.error.URLError(error)), expected)

    def test_other_errors(self):
        self.assertEqual(classify_error(ValueError()), 'invalid-url')
        self.assertEqual(classify_error(RuntimeError()), 'unavailable')

if __name__ == '__main__':
    unittest.main()
