# Fiido Q1S config (display + main board + lights + APC)

from common.model_constants import (
  TYPE_ESCOOTER,
  MOTOR_DUAL,
)
from common.config_main_board_common import Cfg, MotorCfg

type = {
  "ebike_escooter": TYPE_ESCOOTER,
  "single_dual_moor": MOTOR_DUAL,
}

# ===================================================================
# MAC ADDRESSES (all boards)
# ===================================================================
mac_address_display       = [0x68, 0xB6, 0xB3, 0x01, 0xF7, 0xF3]
# Set mac_address_power_switch or mac_address_lights to None if absent.
mac_address_power_switch  = [0x68, 0xB6, 0xB3, 0x01, 0xF7, 0xF1]
mac_address_motor_board   = [0x68, 0xB6, 0xB3, 0x01, 0xF7, 0xF2]
mac_address_lights        = [0x68, 0xB6, 0xB3, 0x01, 0xF7, 0xF4]

# ===================================================================
# MAIN BOARD CONFIGS
# ===================================================================
rear_motor_cfg = MotorCfg(can_id=0)
front_motor_cfg = MotorCfg(can_id=1)

rear_motor_cfg.can_rx_pin = 6
rear_motor_cfg.can_tx_pin = 5
rear_motor_cfg.can_baudrate = 125000
rear_motor_cfg.can_mode = 0

cfg = Cfg()

# Store mode / speed limit
cfg.save_mode_to_nvs = True

cfg.brake_pin = 4

# Right handlebar throttle
cfg.throttle_1_pin = 3
cfg.throttle_1_adc_min = 17500
cfg.throttle_1_adc_max = 49200
cfg.throttle_1_adc_over_max_error = 54500

# Left handlebar throttle
cfg.throttle_2_pin = 2
cfg.throttle_2_adc_min = 17500
cfg.throttle_2_adc_max = 49000
cfg.throttle_2_adc_over_max_error = 54500

# Motors
front_motor_cfg.poles_pair = 15
rear_motor_cfg.poles_pair = 15

rear_motor_cfg.wheel_radius = 0.165
front_motor_cfg.wheel_radius = 0.165

rear_motor_cfg.motor_erpm_max_speed_limit = [
  6330,   # ≈25 km/h
  13263   # ≈55 km/h
]

front_motor_cfg.motor_erpm_max_speed_limit = [
  6330,   # ≈25 km/h
  13263   # ≈55 km/h
]

rear_motor_cfg.vesc_min_temperature_x10 = 850
rear_motor_cfg.vesc_max_temperature_x10 = 1000
rear_motor_cfg.min_temperature_x10 = 700
rear_motor_cfg.max_temperature_x10 = 1100
front_motor_cfg.vesc_min_temperature_x10 = 850
front_motor_cfg.vesc_max_temperature_x10 = 1000
front_motor_cfg.min_temperature_x10 = 700
front_motor_cfg.max_temperature_x10 = 1100

front_motor_cfg.motor_max_current_limit_max = 100.0
rear_motor_cfg.motor_max_current_limit_max = 110.0

front_motor_cfg.motor_min_current_start = 1.0
rear_motor_cfg.motor_min_current_start = 1.0

front_motor_cfg.motor_max_current_limit_min = -100.0
rear_motor_cfg.motor_max_current_limit_min = -100.0

front_motor_cfg.battery_max_current_limit_max = 20.0
rear_motor_cfg.battery_max_current_limit_max = 20.0

front_motor_cfg.battery_max_current_limit_min = -7.0
rear_motor_cfg.battery_max_current_limit_min = -7.0

# Speed-dependent current limiting
front_motor_cfg.motor_current_limit_max_max = 30.0
front_motor_cfg.motor_current_limit_max_min = 50.0
front_motor_cfg.motor_current_limit_max_min_speed = 15.0

rear_motor_cfg.motor_current_limit_max_max = 110.0
rear_motor_cfg.motor_current_limit_max_min = 35.0
rear_motor_cfg.motor_current_limit_max_min_speed = 15.0

# Regen current vs speed
front_motor_cfg.motor_current_limit_min_min = -35.0
front_motor_cfg.motor_current_limit_min_max = -35.0
front_motor_cfg.motor_current_limit_min_max_speed = 25.0

rear_motor_cfg.motor_current_limit_min_min = -45.0
rear_motor_cfg.motor_current_limit_min_max = -45.0
rear_motor_cfg.motor_current_limit_min_max_speed = 25.0

# Battery current limits
front_motor_cfg.battery_current_limit_max_max = 10.0
front_motor_cfg.battery_current_limit_max_min = 12.5
front_motor_cfg.battery_current_limit_max_min_speed = 25.0

rear_motor_cfg.battery_current_limit_max_max = 20.0
rear_motor_cfg.battery_current_limit_max_min = 15.0
rear_motor_cfg.battery_current_limit_max_min_speed = 25.0

# Regen battery current limits
front_motor_cfg.battery_current_limit_min_min = -6.0
front_motor_cfg.battery_current_limit_min_max = -6.0
front_motor_cfg.battery_current_limit_min_max_speed = 25.0

rear_motor_cfg.battery_current_limit_min_min = -6.0
rear_motor_cfg.battery_current_limit_min_max = -6.0
rear_motor_cfg.battery_current_limit_min_max_speed = 25.0

# ===================================================================
# DISPLAY
# ===================================================================
# Display-owned JBD BMS and charging detection
cfg.has_jbd_bms = True
cfg.jbd_bms_bluetooth_name = 'BMS-FiidoQ1S'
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
auto_lights_schedule_enabled = False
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
battery_voltage = 72.0

# Motor power scaling (W) for display
motor_power_max_w = (front_motor_cfg.battery_current_limit_max_min + \
          rear_motor_cfg.battery_current_limit_max_min) \
          * battery_voltage
          
motor_regen_power_max_w = (front_motor_cfg.battery_current_limit_min_max + \
          rear_motor_cfg.battery_current_limit_min_max) \
          * battery_voltage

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
motion_detection_threshold = 8
motion_detection_rate_hz = 25
motion_detection_ac_mode = True
timeout_no_motion_seconds_to_disable_relay = 300
seconds_to_wait_before_movement_detection = 20
