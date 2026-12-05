import unittest

from common.espnow_protocol import parse_frame, parse_frame_into


class BufferedProtocolTests(unittest.TestCase):
  def test_parses_motor_status_from_reused_receive_buffer(self):
    frame = b'2 2 1 49 720 -15 850 30 0 3 250 -2550 270 -2550'
    receive_buffer = bytearray(250)
    receive_buffer[:len(frame)] = frame
    receive_buffer[len(frame):len(frame) + 4] = b'junk'
    fields = [0] * 14

    count = parse_frame_into(receive_buffer, len(frame), fields)

    self.assertEqual(count, 14)
    self.assertEqual(fields, parse_frame(frame))

  def test_counts_extra_fields_without_resizing_output(self):
    fields = [0] * 3
    frame = b'1 2 3 4 5'

    self.assertEqual(parse_frame_into(frame, len(frame), fields), 5)
    self.assertEqual(fields, [1, 2, 3])

  def test_rejects_malformed_and_oversized_numbers(self):
    fields = [0] * 7
    for frame in (b'1 1 2 1 256 0 x', b'1 1 2 1 256 0 -',
                  b'1 1 2 1 256 0 2147483648'):
      self.assertEqual(parse_frame_into(frame, len(frame), fields), -1)


if __name__ == '__main__':
  unittest.main()
