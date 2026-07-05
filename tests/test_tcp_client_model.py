"""Tests for TCP packet reconstruction from an arbitrary byte stream."""
import numpy as np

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
        self._script = list(script)
        self.closed = False

    def recv(self, size: int) -> bytes:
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
        self.closed = True


def _client_with(script) -> TcpClientModel:
    client = TcpClientModel()
    client._socket = FakeSocket(script)
    return client


def _packet(fill: float) -> tuple[bytes, np.ndarray]:
    array = np.full((32, 18), fill, dtype=np.float64)
    return array.tobytes(order="C"), array


def test_one_complete_packet_is_extracted():
    raw, expected = _packet(1.5)
    client = _client_with([raw])
    packets = client.receive_data()
    assert len(packets) == 1
    np.testing.assert_array_equal(packets[0], expected)


def test_packet_split_across_reads_is_reassembled():
    raw, expected = _packet(2.5)
    client = _client_with([raw[:1000], raw[1000:3000], raw[3000:]])
    packets = client.receive_data()
    assert len(packets) == 1
    np.testing.assert_array_equal(packets[0], expected)


def test_partial_tail_stays_buffered_until_completed():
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
    raw, expected = _packet(3.0)
    client = _client_with([raw, b""])
    packets = client.receive_data()
    assert client.connection_lost
    assert not client.is_connected
    assert len(packets) == 1
    np.testing.assert_array_equal(packets[0], expected)


def test_socket_error_sets_connection_lost_and_keeps_extracted_packets():
    raw, expected = _packet(4.0)
    client = _client_with([raw, ConnectionResetError])
    packets = client.receive_data()
    assert client.connection_lost
    assert not client.is_connected
    assert len(packets) == 1
    np.testing.assert_array_equal(packets[0], expected)


def test_receive_after_disconnect_returns_empty_list():
    client = TcpClientModel()
    assert client.receive_data() == []


def test_packet_constants_match_the_data_contract():
    assert TcpClientModel.PACKET_SIZE_BYTES == 32 * 18 * 8  # 4608
