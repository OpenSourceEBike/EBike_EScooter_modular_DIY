#!/usr/bin/env python3
"""Pretty-print scooter telemetry received by a VESC Express over TCP.

The Express exposes a VESC-protocol TCP connection, not a raw CAN socket. This
script uses the LispBM ``can-recv-eid`` extension and prints the resulting
frames. It decodes the Status 1/4/5 and SOC frames consumed by the local main
board firmware. Default connection settings match the Express Wi-Fi access
point.
"""

import argparse
import re
import socket
import sys
import time


COMM_LISP_PRINT = 135
COMM_LISP_REPL_CMD = 138

CAN_COMMANDS = {
    9: "STATUS 1",
    16: "STATUS 4",
    27: "STATUS 5",
    99: "BATTERY SOC",
}

# LispBM prints CAN frames as an ID followed by a typed byte array, for example
# ``(2304 i32 [0 0 0 1 0 10])``. The array type label can vary by firmware.
CAN_FRAME_RE = re.compile(
    r"\(\s*(\d+)\s*(?:(?:i|u)\d+\s+)?\[([^\]]*)\]\s*\)"
)


def crc16(data: bytes) -> int:
    """VESC CRC-16/CCITT, initial value 0 and polynomial 0x1021."""
    crc = 0
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def packet(payload: bytes) -> bytes:
    if not payload:
        raise ValueError("VESC packet payload cannot be empty")
    size = len(payload)
    if size <= 0xFF:
        header = bytes((2, size))
    elif size <= 0xFFFF:
        header = bytes((3, size >> 8, size & 0xFF))
    else:
        raise ValueError("VESC packet payload is too large")
    checksum = crc16(payload)
    return header + payload + bytes((checksum >> 8, checksum & 0xFF, 3))


class VescPacketReader:
    """Decode VESC packets from an arbitrarily chunked TCP byte stream."""

    def __init__(self):
        self.buffer = bytearray()

    def feed(self, data: bytes):
        self.buffer.extend(data)
        packets = []
        while self.buffer:
            try:
                start = next(i for i, value in enumerate(self.buffer) if value in (2, 3, 4))
            except StopIteration:
                self.buffer.clear()
                break
            if start:
                del self.buffer[:start]
            marker = self.buffer[0]
            header_len = {2: 2, 3: 3, 4: 4}[marker]
            if len(self.buffer) < header_len:
                break
            if marker == 2:
                payload_len = self.buffer[1]
            elif marker == 3:
                payload_len = (self.buffer[1] << 8) | self.buffer[2]
            else:
                payload_len = (self.buffer[1] << 16) | (self.buffer[2] << 8) | self.buffer[3]
            packet_len = header_len + payload_len + 3  # CRC16 and end marker
            if len(self.buffer) < packet_len:
                break
            candidate = bytes(self.buffer[:packet_len])
            del self.buffer[:packet_len]
            payload = candidate[header_len : header_len + payload_len]
            expected_crc = (candidate[-3] << 8) | candidate[-2]
            if candidate[-1] == 3 and crc16(payload) == expected_crc:
                packets.append(payload)
        return packets


def send_lisp(sock: socket.socket, source: str):
    sock.sendall(packet(bytes((COMM_LISP_REPL_CMD,)) + source.encode("ascii")))


def decode_lisp_frame(message: str):
    match = CAN_FRAME_RE.search(message)
    if not match:
        return None
    try:
        can_eid = int(match.group(1), 0)
        data = [int(value, 0) & 0xFF for value in match.group(2).split()]
    except ValueError:
        return None
    return can_eid, data


def signed_be(data, offset, size):
    return int.from_bytes(bytes(data[offset : offset + size]), "big", signed=True)


def unsigned_be(data, offset, size):
    return int.from_bytes(bytes(data[offset : offset + size]), "big", signed=False)


def format_can_frame(can_eid: int, data: list[int], raw: bool = False):
    command = (can_eid >> 8) & 0xFF
    node_id = can_eid & 0xFF
    node = {0: "REAR", 1: "FRONT"}.get(node_id, f"NODE {node_id}")
    stamp = time.strftime("%H:%M:%S")

    if command not in CAN_COMMANDS:
        print(
            f"{stamp} | OTHER CAN FRAME | {node:<7} | "
            f"EID 0x{can_eid:08X} | CMD {command:3d} | DLC {len(data)} | "
            f"DATA {bytes(data).hex(' ')}",
            flush=True,
        )
        return

    label = CAN_COMMANDS.get(command, f"UNKNOWN CMD {command}")
    values = ""

    if command == 9 and len(data) >= 6:
        erpm = signed_be(data, 0, 4)
        motor_current = signed_be(data, 4, 2) / 10
        values = f"ERPM {erpm:>7} | Motor current {motor_current:>6.1f} A"
    elif command == 16 and len(data) >= 6:
        fet_temp = signed_be(data, 0, 2) / 10
        motor_temp = signed_be(data, 2, 2) / 10
        battery_current = signed_be(data, 4, 2) / 10
        fet_text = "N/A" if fet_temp < -50 or fet_temp > 200 else f"{fet_temp:.1f} °C"
        motor_text = "N/A" if motor_temp < -50 or motor_temp > 200 else f"{motor_temp:.1f} °C"
        values = (f"FET {fet_text:>8} | Motor temp {motor_text:>8} | "
                  f"Battery current {battery_current:>6.1f} A")
    elif command == 27 and len(data) >= 6:
        voltage = unsigned_be(data, 4, 2) / 10
        values = f"Battery voltage {voltage:>6.1f} V"
    elif command == 99 and len(data) >= 2:
        soc = min(1000, unsigned_be(data, 0, 2)) / 10
        values = f"Battery SOC {soc:>5.1f}%"
    else:
        values = f"DLC {len(data)} | Data {bytes(data).hex(' ')}"

    line = f"{stamp} | {node:<5} | CAN ID 0x{can_eid:08X} | {label:<12} | {values}"
    if raw and data:
        line += f" | RAW {bytes(data).hex(' ')}"
    print(line, flush=True)


def print_packet(payload: bytes, raw: bool = False):
    if not payload:
        return False
    if payload[0] == COMM_LISP_PRINT:
        message = payload[1:].decode("utf-8", errors="replace").replace("\x00", "")
        frame = decode_lisp_frame(message)
        if frame is not None:
            format_can_frame(*frame, raw=raw)
            return True
        elif message.strip():
            print(message, end="" if message.endswith("\n") else "\n", flush=True)
    else:
        print(f"VESC packet {payload[0]}: {payload[1:].hex(' ')}", flush=True)
    return False


def print_idle_confirmation(last_frame_time: float) -> float:
    now = time.monotonic()
    if now - last_frame_time >= 1.0:
        print(f"{time.strftime('%H:%M:%S')} | No CAN frames received for 1 second.", flush=True)
        return now
    return last_frame_time


def run(host: str, port: int, raw: bool = False):
    # This expression runs only in RAM. The receive timeout lets the host
    # stop the loop without leaving it blocked forever waiting for a frame.
    start_sniffer = (
        "{ (def py-can-sniffer-running t) "
        "(print \"CAN listener active (extended IDs)\") "
        "(loopwhile py-can-sniffer-running { "
        "(let ((frame (can-recv-eid 0.25))) "
        "(if (eq frame 'timeout) nil (print frame))) }) }"
    )
    stop_sniffer = "(setq py-can-sniffer-running nil)"

    print(f"Connecting to VESC Express at {host}:{port} ...", flush=True)
    with socket.create_connection((host, port), timeout=5) as sock:
        sock.settimeout(0.5)
        reader = VescPacketReader()
        print("Connected. Starting extended-CAN listener; press Ctrl+C to stop.", flush=True)
        send_lisp(sock, start_sniffer)
        last_frame_time = time.monotonic()
        try:
            while True:
                try:
                    data = sock.recv(4096)
                except socket.timeout:
                    last_frame_time = print_idle_confirmation(last_frame_time)
                    continue
                if not data:
                    print("VESC Express closed the TCP connection.", file=sys.stderr)
                    return
                for payload in reader.feed(data):
                    if print_packet(payload, raw=raw):
                        last_frame_time = time.monotonic()
        except KeyboardInterrupt:
            print("\nStopping CAN listener ...", flush=True)
            # The Express limits Lisp REPL submissions to 2 Hz.
            time.sleep(0.55)
            try:
                send_lisp(sock, stop_sniffer)
                deadline = time.monotonic() + 1.0
                while time.monotonic() < deadline:
                    try:
                        data = sock.recv(4096)
                    except socket.timeout:
                        continue
                    if not data:
                        break
                    for payload in reader.feed(data):
                        print_packet(payload, raw=raw)
            except OSError:
                pass
            print("Stopped. If the Express disconnected before receiving the stop command, restart it to end the remote listener.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="192.168.4.1", help="VESC Express IP (default: 192.168.4.1)")
    parser.add_argument("--port", type=int, default=65102, help="VESC Express TCP port (default: 65102)")
    parser.add_argument("--raw", action="store_true", help="also include raw CAN data bytes")
    args = parser.parse_args()
    try:
        run(args.host, args.port, raw=args.raw)
    except OSError as exc:
        parser.error(f"cannot connect/read {args.host}:{args.port}: {exc}")


if __name__ == "__main__":
    main()
