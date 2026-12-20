"""Client for the binary monitor of VICE, API version 2 (Spec 021, research R3)."""

from __future__ import annotations

import contextlib
import socket
import struct
import time

STX, API = 0x02, 0x02
CMD_MEM_GET = 0x01
CMD_MEM_SET = 0x02
CMD_EXIT = 0xAA
CMD_QUIT = 0xBB
CMD_KEYFEED = 0x72
CMD_INFO = 0x85
EVENT_ID = 0xFFFFFFFF
MAX_FEED = 255


class MonitorError(Exception):
    pass


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class Monitor:
    def __init__(self, port: int, timeout: float = 20.0, alive=lambda: True) -> None:
        deadline = time.monotonic() + timeout
        while True:
            try:
                self.sock = socket.create_connection(("127.0.0.1", port), timeout=10)
                break
            except OSError:
                if time.monotonic() > deadline or not alive():
                    raise MonitorError(f"Keine Verbindung zum Binary Monitor auf Port {port}") from None
                time.sleep(0.2)
        self._request = 0
        self._buffer = b""

    def close(self) -> None:
        with contextlib.suppress(OSError):
            self.sock.close()

    def _recv_exact(self, count: int) -> bytes:
        while len(self._buffer) < count:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("VICE hat die Verbindung geschlossen")
            self._buffer += chunk
        data, self._buffer = self._buffer[:count], self._buffer[count:]
        return data

    def _read_response(self) -> tuple[int, int, int, bytes]:
        head = self._recv_exact(12)
        stx, _api, length, rtype, error, request = struct.unpack("<BBIBBI", head)
        if stx != STX:
            raise MonitorError(f"Unerwartete Antwort: {head.hex()}")
        return rtype, error, request, self._recv_exact(length)

    def call(self, command: int, body: bytes = b"") -> bytes:
        self._request += 1
        self.sock.sendall(struct.pack("<BBIIB", STX, API, len(body), self._request, command) + body)
        while True:  # Skip events (stopped, resumed …)
            _rtype, error, request, data = self._read_response()
            if request == self._request:
                if error:
                    raise MonitorError(f"Befehl ${command:02X} fehlgeschlagen: Fehler ${error:02X}")
                return data

    def mem_get(self, start: int, end: int, memspace: int = 0) -> bytes:
        data = self.call(CMD_MEM_GET, struct.pack("<BHHBH", 0, start, end, memspace, 0))
        (count,) = struct.unpack_from("<H", data)
        return data[2:2 + count]

    def mem_set(self, start: int, data: bytes, memspace: int = 0) -> None:
        end = start + len(data) - 1
        self.call(CMD_MEM_SET, struct.pack("<BHHBH", 0, start, end, memspace, 0) + data)

    def resume(self) -> None:
        self.call(CMD_EXIT)

    def feed(self, text: str) -> None:
        raw = text.encode("latin-1")
        for index in range(0, len(raw), MAX_FEED):
            part = raw[index:index + MAX_FEED]
            self.call(CMD_KEYFEED, bytes([len(part)]) + part)

    def info(self) -> str:
        data = self.call(CMD_INFO)
        count = data[0]
        return ".".join(str(b) for b in data[1:1 + count])

    def quit(self) -> None:
        with contextlib.suppress(ConnectionError, OSError):
            self.call(CMD_QUIT)
        self.close()
