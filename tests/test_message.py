# MIT License

# Copyright (c) 2023-2026 Openbitlab Team

# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:

# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.

# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import unittest

from srvbeat.message import Message, MessageParsingError


class TestMessage(unittest.TestCase):
    def test_repr(self):
        msg = Message("test", 1, {"hello": 2})
        self.assertEqual(msg.__repr__(), "name: test, proto: 1, data: {'hello': 2}")

    def test_repr_hides_token(self):
        msg = Message("test", 2, {"hello": 2}, "s3cr3t")
        self.assertNotIn("s3cr3t", msg.__repr__())

    def test_parse_v1_without_token(self):
        msg = Message.parse("SB|1|test|hello:2|gb")
        self.assertEqual(msg.name, "test")
        self.assertEqual(msg.proto, 1)
        self.assertIsNone(msg.token)
        self.assertEqual(msg.data, {"hello": "2"})

    def test_parse_v2_with_token(self):
        msg = Message.parse(b"SB|2|s3cr3t|test|CPU:50|DISK:23,54,86|gb")
        self.assertEqual(msg.name, "test")
        self.assertEqual(msg.proto, 2)
        self.assertEqual(msg.token, "s3cr3t")
        self.assertEqual(msg.data, {"CPU": "50", "DISK": ["23", "54", "86"]})

    def test_parse_v2_without_metrics(self):
        for raw in ("SB|2|s3cr3t|test|gb", "SB|2|s3cr3t|test||gb"):
            msg = Message.parse(raw)
            self.assertEqual(msg.name, "test")
            self.assertEqual(msg.token, "s3cr3t")
            self.assertEqual(msg.data, {})

    def test_parse_value_with_colon(self):
        msg = Message.parse("SB|2|s3cr3t|test|time:12:30|gb")
        self.assertEqual(msg.data, {"time": "12:30"})

    def test_parse_invalid_magic(self):
        for raw in ("XX|2|s3cr3t|test|gb", "SB|2|s3cr3t|test|XX", "SB|2"):
            with self.assertRaises(MessageParsingError):
                Message.parse(raw)

    def test_parse_invalid_proto(self):
        for raw in ("SB|x|s3cr3t|test|gb", "SB|3|s3cr3t|test|gb"):
            with self.assertRaises(MessageParsingError):
                Message.parse(raw)
