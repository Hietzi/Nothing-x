"""Ask the earbuds which RFCOMM channel serves the Nothing control service."""
import socket
import struct
import uuid

SERVICE = uuid.UUID("aeac4a03-dff5-498f-843a-34487cf133eb")


def parse_channel(attributes):
    # RFCOMM descriptor: UUID16 0x0003 followed by a uint8 channel number
    marker = b"\x19\x00\x03\x08"
    index = attributes.find(marker)
    if index < 0 or index + len(marker) >= len(attributes):
        return 0
    channel = attributes[index + len(marker)]
    return channel if 1 <= channel <= 30 else 0


def find_channel(address, timeout=4.0):
    attributes = bytearray()
    continuation = b"\x00"
    with socket.socket(socket.AF_BLUETOOTH, socket.SOCK_SEQPACKET, socket.BTPROTO_L2CAP) as link:
        link.settimeout(timeout)
        link.connect((address, 1))
        for transaction in range(1, 17):
            parameters = (b"\x35\x11\x1c" + SERVICE.bytes + b"\xff\xff"
                          + b"\x35\x03\x09\x00\x04" + continuation)
            link.send(struct.pack(">BHH", 0x06, transaction, len(parameters)) + parameters)
            reply = link.recv(65535)
            if len(reply) < 8 or reply[0] != 0x07:
                break
            count = struct.unpack(">H", reply[5:7])[0]
            attributes += reply[7:7 + count]
            continuation = reply[7 + count:]
            if not continuation or continuation[0] == 0:
                break
    return parse_channel(bytes(attributes))
