import unittest
from unittest.mock import Mock
from urllib.error import HTTPError
from urllib.request import Request

from apoio.http_retry import RetryDeferred, open_with_retry


class RetryTests(unittest.TestCase):
    def exercise(self, headers, success):
        opener, sleep = Mock(), Mock()
        req = Request("https://synthetic.invalid", data=b"zip", headers={"Idempotency-Key": "same"})
        opener.open.side_effect = [HTTPError(req.full_url, 429, "", h, None) for h in headers] + [42]
        if success:
            self.assertEqual(open_with_retry(opener, req, 20, sleep=sleep, jitter=lambda: .5), 42)
        else:
            with self.assertRaises(RetryDeferred):
                open_with_retry(opener, req, 20, sleep=sleep, jitter=lambda: .5)
        self.assertTrue(all(call.args == (req,) for call in opener.open.call_args_list))
        return [call.args[0] for call in sleep.call_args_list]

    def test_explicit_and_missing_header(self):
        self.assertEqual(self.exercise([{"Retry-After":"3"}, {}], True), [3.5, 60.5])

    def test_limits_and_invalid_header_defer(self):
        self.assertEqual(self.exercise([{"Retry-After":"1"}]*4, False), [1.5]*3)
        self.assertEqual(self.exercise([{"Retry-After":"181"}], False), [])
        self.assertEqual(self.exercise([{"Retry-After":"bad"}], False), [])
