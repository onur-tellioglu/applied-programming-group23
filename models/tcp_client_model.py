"""TCP transport for the EMG stream (client side of the Exercise 5 server).

Data contract with the server:
    32 channels x 18 samples x float64 = 4608 bytes per packet,
    row-major (the server sends current_window.tobytes(order="C")).

TCP is a byte stream: one recv() may return part of a packet or several
packets. Bytes are collected in a buffer and complete packets extracted
once at least 4608 bytes are available.

The socket is non-blocking so recv() can never freeze the Qt event
loop; a QTimer in the ViewModel polls receive_data() instead of a
receive thread (the course pattern from Exercise 5).

This model stores no history - it returns packets and forgets them.
Session storage is SignalRecorder's job.
"""
import socket

import numpy as np


class TcpClientModel:
    """Non-blocking TCP client that yields complete EMG packets.

    Holds the socket and the byte buffer that spans recv() calls. The
    class constants below are the data contract with the server; the
    tests assert them so a silent server-side change is caught.
    """

    CHANNELS = 32
    SAMPLES_PER_PACKET = 18
    DTYPE = np.float64
    PACKET_SIZE_BYTES = CHANNELS * SAMPLES_PER_PACKET * np.dtype(DTYPE).itemsize

    def __init__(self, host: str = "localhost"):
        """Prepare a disconnected client for `host`.

        The host is fixed at construction because the assignment only
        asks for a port input; no socket is opened until connect().
        """
        self.host = host
        self._socket: socket.socket | None = None
        self._byte_buffer = bytearray()
        self.connection_lost = False

    @property
    def is_connected(self) -> bool:
        """True while a socket is open (independent of connection_lost)."""
        return self._socket is not None

    def connect(self, port: int) -> None:
        """Open the TCP connection; raises OSError if the server is absent.

        The connect() call itself is blocking (it either succeeds or
        raises quickly for a refused local port); only afterwards is the
        socket switched to non-blocking mode for recv().
        """
        if self.is_connected:
            return
        self.connection_lost = False
        self._byte_buffer.clear()
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.connect((self.host, port))
        except OSError:
            sock.close()
            raise
        sock.setblocking(False)
        self._socket = sock

    def disconnect(self) -> None:
        """Close the connection; safe to call when already closed."""
        if self._socket is not None:
            self._socket.close()
            self._socket = None

    def receive_data(self) -> list[np.ndarray]:
        """Drain the socket and return every complete (32, 18) packet.

        Returns an empty list when no full packet is ready. On an empty
        recv() (server closed the stream) or a socket error, latches
        connection_lost, disconnects, and still returns whatever
        complete packets were buffered - the stream's tail is not lost.

        Returned arrays are read-only views (np.frombuffer over an
        immutable bytes object, so flags.writeable is False). No current
        caller mutates a packet in place; if one ever needs to, call
        .copy() on it first.
        """
        if not self.is_connected:
            return []
        while True:
            try:
                new_bytes = self._socket.recv(self.PACKET_SIZE_BYTES)
            except BlockingIOError:
                break                      # no more data right now
            except OSError:
                self.connection_lost = True
                self.disconnect()
                break
            if not new_bytes:              # orderly shutdown by the server
                self.connection_lost = True
                self.disconnect()
                break
            self._byte_buffer.extend(new_bytes)
        return self._extract_packets()

    def _extract_packets(self) -> list[np.ndarray]:
        """Convert buffered bytes into (32, 18) float64 arrays."""
        packets = []
        while len(self._byte_buffer) >= self.PACKET_SIZE_BYTES:
            packet_bytes = bytes(self._byte_buffer[: self.PACKET_SIZE_BYTES])
            del self._byte_buffer[: self.PACKET_SIZE_BYTES]
            flat = np.frombuffer(packet_bytes, dtype=self.DTYPE)
            packets.append(flat.reshape(self.CHANNELS, self.SAMPLES_PER_PACKET))
        return packets
