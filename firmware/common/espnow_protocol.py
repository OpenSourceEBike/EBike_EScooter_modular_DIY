"""Shared ESPNOW frame helpers for the firmware."""

BOARD_DISPLAY = 1
BOARD_MOTOR = 2
BOARD_LIGHTS = 3
BOARD_POWER_SWITCH = 4

MSG_COMMAND = 1
MSG_STATUS = 2

HEALTH_MOTOR_LIGHTS_TX_OK = 1 << 0
HEALTH_MOTOR_REAR_SPEED_VALID = 1 << 4
HEALTH_MOTOR_FRONT_SPEED_VALID = 1 << 5

POWER_SWITCH_CMD = 1
POWER_CONFIG_CMD = 2


def _encode(parts):
  return " ".join(str(int(part)) for part in parts).encode("ascii")


def build_command(src_id, dst_id, *payload):
  return _encode((MSG_COMMAND, src_id, dst_id) + tuple(payload))


def build_status(src_id, dst_id, health_bitmap, *payload):
  return _encode((MSG_STATUS, src_id, dst_id, health_bitmap) + tuple(payload))


def parse_frame(msg):
  try:
    return [int(part) for part in msg.decode("ascii").split()]
  except Exception:
    return None


def parse_frame_into(msg, length, out):
  """Parse an ASCII frame into a reusable integer list.

  Return the number of fields, or -1 for invalid input. Extra fields are
  counted but not stored, so callers can keep a fixed-size output buffer.
  """
  field_count = 0
  index = 0
  while index < length:
    char = msg[index]
    if char == 32 or 9 <= char <= 13:
      index += 1
      continue

    sign = 1
    if char == 45 or char == 43:
      if char == 45:
        sign = -1
      index += 1
      if index >= length:
        return -1
      char = msg[index]

    if char < 48 or char > 57:
      return -1
    value = 0
    while index < length:
      char = msg[index]
      if char < 48 or char > 57:
        break
      value = value * 10 + char - 48
      if value > 2147483647:
        return -1
      index += 1
    if field_count < len(out):
      out[field_count] = sign * value
    field_count += 1
    if index < length:
      if char != 32 and not 9 <= char <= 13:
        return -1

  return field_count
