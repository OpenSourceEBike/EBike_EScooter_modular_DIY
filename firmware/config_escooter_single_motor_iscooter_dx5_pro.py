# iScooter DX5 Pro config (display + main board + lights + APC)

from common.model_constants import (
  TYPE_ESCOOTER,
  MOTOR_SINGLE,
)
from common.config_main_board_common import Cfg, MotorCfg

type = {
  "ebike_escooter": TYPE_ESCOOTER,
  "single_dual_moor": MOTOR_SINGLE,
}

# ===================================================================
# MAC ADDRESSES (all boards)
# ===================================================================
mac_address_motor_board   = [0x68, 0xB6, 0xB3, 0x01, 0xF8, 0xE0]
mac_address_display       = [0x68, 0xB6, 0xB3, 0x01, 0xF8, 0xE1]
# Set mac_address_power_switch or mac_address_lights to None if absent.
mac_address_power_switch  = None # [0x68, 0xB6, 0xB3, 0x01, 0xF8, 0xE2]
mac_address_lights        = None # [0x68, 0xB6, 0xB3, 0x01, 0xF8, 0xE3]

# ===================================================================
# MAIN BOARD CONFIGS
# ===================================================================
rear_motor_cfg = MotorCfg(can_id=0)
front_motor_cfg = None

rear_motor_cfg.can_rx_pin = 6
rear_motor_cfg.can_tx_pin = 5
rear_motor_cfg.can_baudrate = 500000
rear_motor_cfg.can_mode = 0

cfg = Cfg()

# Store mode / speed limit
cfg.save_mode_to_nvs = True

cfg.brake_pin = 4

# Nominal battery voltage for display power estimates
battery_voltage = 54.0
# Right handlebar throttle
cfg.throttle_1_pin = 3
cfg.throttle_1_adc_min = 16500
cfg.throttle_1_adc_max = 46000
cfg.throttle_1_adc_over_max_error = 54500

# Motors
rear_motor_cfg.poles_pair = 30
rear_motor_cfg.wheel_radius = 0.216

rear_motor_cfg.motor_erpm_max_speed_limit = [
  9215,   # ≈25 km/h
  22115   # ≈60 km/h
]

rear_motor_cfg.vesc_min_temperature_x10 = 750
rear_motor_cfg.vesc_max_temperature_x10 = 1000
rear_motor_cfg.min_temperature_x10 = 650
rear_motor_cfg.max_temperature_x10 = 950

rear_motor_cfg.motor_max_current_limit_max = 150.0
rear_motor_cfg.motor_min_current_start = 1.0
rear_motor_cfg.motor_max_current_limit_min = -75.0

rear_motor_cfg.battery_max_current_limit_max = 40.0
rear_motor_cfg.battery_max_current_limit_min = -8.0

# Speed-dependent current limiting
rear_motor_cfg.motor_current_limit_max_max = 150.0
rear_motor_cfg.motor_current_limit_max_min = 100.0
rear_motor_cfg.motor_current_limit_max_min_speed = 15.0

# Regen current
rear_motor_cfg.motor_current_limit_min_min = -75.0
rear_motor_cfg.motor_current_limit_min_max = -50.0
rear_motor_cfg.motor_current_limit_min_max_speed = 15.0

# Battery current limits
rear_motor_cfg.battery_current_limit_max_max = 40.0
rear_motor_cfg.battery_current_limit_max_min = 30.0
rear_motor_cfg.battery_current_limit_max_min_speed = 15.0

# Regen battery current limits
rear_motor_cfg.battery_current_limit_min_min = -8.0
rear_motor_cfg.battery_current_limit_min_max = -6.0
rear_motor_cfg.battery_current_limit_min_max_speed = 15.0

# ===================================================================
# DISPLAY / LIGHTS / APC CONFIGS
# ===================================================================
# Display-owned JBD BMS and charging detection
cfg.has_jbd_bms = False
cfg.jbd_bms_bluetooth_name = 'BMS-iScooterDX5Pro'
cfg.bms_debug = False
cfg.charge_current_threshold_a_x100 = 50
cfg.charge_detect_hold_ms = 1000

# LCD ST7565 pins
pin_spi_mosi = 43
pin_spi_clk = 44
pin_dc = 13
pin_cs = 12
pin_rst = 11
pin_bl = 10

spi_baud = 10_000_000

# RTC date/time feature and settings.
# This feature is optional and can be ignored.
enable_rtc_time = True
# I2C pins used by the RTC chip.
rtc_scl_pin = 8
rtc_sda_pin = 7

# Required timezone name used to select UTC offset and DST rules.
rtc_timezone = "Europe/Lisbon"
# Verbose RTC initialization and WiFi/NTP sync logging.
rtc_debug = False
# Print boot timing checkpoints on the display board startup.
boot_timing_debug = False
espnow_debug = False
# Display and motor board ESP32-S3: 20.0 dBm verified as the maximum WiFi power.
wifi_tx_power_dbm = {
  "display": 20.0,
  "motor_board": 20.0,
}

# RTC WiFi/NTP sync per-step timeouts. Sync starts 2 s after charging entry.
rtc_wifi_timeout_s = 10
rtc_ntp_timeout_s = 3

# Automatic lights schedule using local RTC time.
# This feature is optional and can be ignored.
auto_lights_schedule_enabled = True
auto_lights_schedule_enabled_at_boot_only = True
auto_lights_on_hour = 19
auto_lights_on_minute = 0
auto_lights_off_hour = 7
auto_lights_off_minute = 0

# Backlight auto-off while staying on idle display screens.
backlight_timeout_ms = 60000 # 1 minute
# Auto-return from Main to Boot after inactivity.
main_screen_timeout_ms = 600000 # 10 minutes

# Power button pin (active-low with PULL_UP)
power_button_pin = 6
lights_button_pin = 5

# Button duration windows
power_btn_click_min_ms = 100
power_btn_long_ms = 1000
debounce_ms = 30

# Nominal battery voltage for display power estimates
battery_voltage = 54.0

# Motor power scaling (W) for display
motor_power_max_w = rear_motor_cfg.battery_current_limit_max_min * battery_voltage
motor_regen_power_max_w = rear_motor_cfg.battery_current_limit_min_max * battery_voltage

# Tail light brake blink (for scooters without a dedicated brake light)
tail_always_enabled = True
brake_tail_blink_enable = True
brake_tail_on_ms = 400
brake_tail_off_ms = 100

# Automatic Power Control board defaults.
# This board/feature is optional and can be ignored. In that case,
# motion_detection_threshold: 0..255
#   12 = current configured value (more sensitive than 16)
#   16 = fairly sensitive, common starting point
#   32 = moderate
#   64 = hard to trigger
#   127 = very hard to trigger
#   255 = maximum threshold, hardest to trigger
# motion_detection_rate_hz: 3, 6, 12, 25, 50, 100, 200, 400, 800, 1600, 3200
#   default 25; unsupported values are rounded to the nearest supported rate
motion_detection_threshold = 12
motion_detection_rate_hz = 25
motion_detection_ac_mode = False
timeout_no_motion_seconds_to_disable_relay = 300
seconds_to_wait_before_movement_detection = 20
