"""Tests for TCP packet reconstruction from an arbitrary byte stream."""
import socket

import numpy as np
import pytest

from models.tcp_client_model import TcpClientModel


class FakeSocket:
    """Replays scripted recv() results.

    Script items: bytes objects, or an exception class (raised).
    BlockingIOError means "no more data right now"; other OSError
    subclasses (e.g. ConnectionResetError) simulate a genuine transport
    failure. Bytes items longer than the requested size are truncated
    and the remainder requeued, matching real socket.recv(bufsize)
    semantics. When the script is exhausted, BlockingIOError is raised
    so receive_data() terminates.
    """

    def __init__(self, script):
        """Queue the scripted recv() results, newest call first."""
        self._script = list(script)
        self.closed = False

    def recv(self, size: int) -> bytes:
        """Return (or raise) the next scripted item, honouring `size`."""
        if not self._script:
            raise BlockingIOError
        item = self._script.pop(0)
        if isinstance(item, type) and issubclass(item, BaseException):
            raise item
        if len(item) > size:
            self._script.insert(0, item[size:])
            item = item[:size]
        return item

    def close(self) -> None:
        """Record that the client closed the socket."""
        self.closed = True


def _client_with(script) -> TcpClientModel:
    """Client wired to a FakeSocket, bypassing connect()."""
    client = TcpClientModel()
    client._socket = FakeSocket(script)
    return client


def _packet(fill: float) -> tuple[bytes, np.ndarray]:
    """One wire-format packet and the array it must decode back into."""
    array = np.full((32, 18), fill, dtype=np.float64)
    return array.tobytes(order="C"), array


def test_one_complete_packet_is_extracted():
    """The simple case: exactly one packet arrives in one recv()."""
    raw, expected = _packet(1.5)
    client = _client_with([raw])
    packets = client.receive_data()
    assert len(packets) == 1
    np.testing.assert_array_equal(packets[0], expected)


def test_packet_split_across_reads_is_reassembled():
    """Three partial reads still produce one packet: TCP has no frames."""
    raw, expected = _packet(2.5)
    client = _client_with([raw[:1000], raw[1000:3000], raw[3000:]])
    packets = client.receive_data()
    assert len(packets) == 1
    np.testing.assert_array_equal(packets[0], expected)


def test_partial_tail_stays_buffered_until_completed():
    """An incomplete tail survives across calls instead of being dropped."""
    raw_a, expected_a = _packet(1.0)
    raw_b, expected_b = _packet(2.0)
    client = _client_with([raw_a + raw_b[:100]])
    first = client.receive_data()
    assert len(first) == 1
    np.testing.assert_array_equal(first[0], expected_a)

    client._socket = FakeSocket([raw_b[100:]])
    second = client.receive_data()
    assert len(second) == 1
    np.testing.assert_array_equal(second[0], expected_b)


def test_empty_recv_sets_connection_lost_and_keeps_extracted_packets():
    """An orderly server shutdown still hands back the stream's tail."""
    raw, expected = _packet(3.0)
    client = _client_with([raw, b""])
    packets = client.receive_data()
    assert client.connection_lost
    assert not client.is_connected
    assert len(packets) == 1
    np.testing.assert_array_equal(packets[0], expected)


def test_socket_error_sets_connection_lost_and_keeps_extracted_packets():
    """A hard transport failure behaves like the orderly case, not a crash."""
    raw, expected = _packet(4.0)
    client = _client_with([raw, ConnectionResetError])
    packets = client.receive_data()
    assert client.connection_lost
    assert not client.is_connected
    assert len(packets) == 1
    np.testing.assert_array_equal(packets[0], expected)


def test_receive_after_disconnect_returns_empty_list():
    """Polling a closed client is harmless - the QTimer may still fire."""
    client = TcpClientModel()
    assert client.receive_data() == []


def test_packet_constants_match_the_data_contract():
    """Guard the 4608-byte contract against an accidental constant change."""
    assert TcpClientModel.PACKET_SIZE_BYTES == 32 * 18 * 8  # 4608


def test_connect_and_disconnect_round_trip_over_a_real_socket():
    """Every other test injects a FakeSocket directly into `_socket`, so
    `connect()`/`disconnect()` themselves are otherwise untested. Exercise
    them against a real loopback listener instead."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("localhost", 0))
    server.listen(1)
    port = server.getsockname()[1]
    server_conn = None
    try:
        client = TcpClientModel()
        client.connect(port)
        server_conn, _ = server.accept()
        assert client.is_connected
        assert not client.connection_lost

        client.connect(port)  # already connected: a no-op, not a re-dial
        assert client.is_connected

        client.disconnect()
        assert not client.is_connected

        client.disconnect()  # idempotent: no error when already closed
    finally:
        if server_conn is not None:
            server_conn.close()
        server.close()


def test_connect_raises_oserror_and_stays_disconnected_when_refused():
    """A port nothing is listening on must let OSError propagate uncaught
    (the ViewModel is responsible for catching it, per the class docstring)
    and must not leave a half-open socket behind."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.bind(("localhost", 0))
    port = probe.getsockname()[1]
    probe.close()  # freed immediately: bound but never listened on, no TIME_WAIT

    client = TcpClientModel()
    with pytest.raises(OSError):
        client.connect(port)
    assert not client.is_connected
