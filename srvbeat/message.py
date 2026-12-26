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


class MessageParsingError(Exception):
    pass


PROTO_V1 = 1  # SB|1|<name>|<k:v|...>|gb
PROTO_V2 = 2  # SB|2|<token>|<name>|<k:v|...>|gb
SUPPORTED_PROTOS = (PROTO_V1, PROTO_V2)


def parseFields(fields):
    kps = {}

    for x in fields:
        if not x:
            continue

        key, _, value = x.partition(":")
        if not key:
            raise MessageParsingError(f"Invalid field {x}")

        kps[key] = value.split(",")

        if len(kps[key]) == 1:
            kps[key] = kps[key][0]

    return kps


class Message:
    def __init__(self, name, proto, data, token=None):
        self.name = name
        self.proto = proto
        self.data = data
        self.token = token

    def __repr__(self):
        return f"name: {self.name}, proto: {self.proto}, data: {self.data}"

    # TODO:
    # def encode(self, message):

    @staticmethod
    def parse(rdata):
        msg = rdata if isinstance(rdata, str) else rdata.decode("ascii")
        msg_l = msg.split("|")

        if len(msg_l) < 4 or msg_l[0] != "SB" or msg_l[-1] != "gb":
            raise MessageParsingError("Invalid magics")

        try:
            proto = int(msg_l[1])
        except ValueError:
            raise MessageParsingError("Invalid protocol version")

        if proto not in SUPPORTED_PROTOS:
            raise MessageParsingError(f"Unsupported protocol version {proto}")

        # protocol 2 carries the auth token right after the version
        index = 3 if proto == PROTO_V2 else 2

        if len(msg_l) < index + 2:
            raise MessageParsingError("Invalid message length")

        token = msg_l[2] if proto == PROTO_V2 else None
        name = msg_l[index]
        fields = msg_l[index + 1 : -1]

        return Message(name, proto, parseFields(fields), token)
