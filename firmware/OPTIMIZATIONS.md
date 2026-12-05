# ESP32-S3 firmware optimizations

## Scope

This document records completed and open performance work in the maintained
scooter firmware. The 2026-10-05 review covers the Motor, Display, Lights and
Power boards, shared radio helpers, and the active JBD BMS charging path.
Target timing and heap measurements are still required before changing
control-loop behavior.

## Implemented optimizations

| Area | Change | Rationale |
| --- | --- | --- |
| Motor Board | Replaced per-pass list/generator/`zip` work with explicit rear/front scalar paths. `Throttle.refresh()` updates cached scalar values; the compatibility `value` property remains for other callers. ADC and throttle-to-ERPM scaling use bounded integer arithmetic; CAN Status 1/4/5 and SOC are decoded directly from the received buffer rather than through `struct.unpack_from()` tuples. | At 50 Hz, transient MicroPython objects create regular garbage-collection pressure and timing jitter. The rear/front path preserves each VESC's separate speed limit and prior clamping/dead-zone behavior. |
| Lights Board | The ESP-NOW helper now accepts an output dictionary. Lights allocates it once and clears/refills it per 25 ms receive pass. | An idle receive loop formerly allocated a new dictionary on every iteration. The returned mapping and latest-per-source behavior remain identical. |
| Motor and Display | The scooter hot receive loops use `recvinto()` and a fixed integer buffer for ASCII fields, keeping only the latest valid motor command or status. | Avoids per-packet peer/message objects, decoded strings, split-token lists and decoded integer lists in these loops. |
| Display rendering | LCD flush compares each page with a 1 KiB shadow buffer; the motor-power widget caches arc coordinates and its progress breakpoint. | Limits unchanged page transfers and repeated geometry allocations. The shadow buffer costs RAM, and target timing remains unmeasured. |

## Open optimization opportunities

| ID | Priority | Evidence | Recommended next step |
| --- | --- | --- | --- |
| OPT-01 | Medium | `parse_frame()` still decodes ASCII, splits it, and builds an integer list for the 25 ms Lights loop, the Power Board and non-hot decoder paths. The scooter Motor and Display hot paths now use `parse_frame_into()`. | Adapt the remaining receivers only after profiling their heap churn and latency; preserve source-specific latest-packet behavior. |
| OPT-02 | Low | The 100 ms Motor Board current-limit task calls floating-point `map_range()` eight times in dual-motor mode. | Convert only after target measurements confirm it matters; retain the present interpolation semantics or validate any fixed-point rounding at every configuration breakpoint. |
| OPT-03 | Measurement | `ui_task()` targets a 50 ms update/render period. The current duration of `MAIN` rendering after the widget and LCD optimizations has not been measured on hardware. | Measure total update/render/flush time and event-loop gaps during changing power, warnings and screen transitions. Adjust the cadence only from current measurements. |
| OPT-04 | Measurement | The MicroPython CAN driver's `recv()` API creates the received frame object. This is outside the firmware Python layer but can contribute to automatic GC under high CAN traffic. | Measure heap delta and worst-case 20 ms jitter with one/two VESCs. Consider driver-level buffer reuse only if measurements show it is necessary and the patched port supports it. |
| OPT-05 | Low | With EU daylight saving enabled, each Display `date_time()` call recomputes both last-Sunday transition dates using repeated `mktime()` calls. The clock text updates once per second, and the light schedule can request a second conversion in the same pass. | Cache March/October transition days by year, refreshing at a year change; compare boundary behavior before and after on host and measure the target cost before prioritizing. |
| OPT-06 | Low | The Power Board calls `save_power_settings_to_nvs()` on every boot, even when the loaded settings are valid and unchanged; the helper writes five keys and commits. | Persist only when defaults must be installed or values actually change; verify first-boot migration and recovery from invalid NVS values. Measure boot time/flash activity before claiming a gain. |
| OPT-07 | Medium | The Display configures the JBD client with `interleave_cells=True`, so every other BLE query requests cell voltages. The active charging path reads only BASIC pack voltage/current; no production caller reads the cell getter. | Consider BASIC-only polling for the maintained scooter profile. Compare fresh-current latency, BLE/ESP-NOW coexistence and BMS behavior on hardware before changing the query mix. |
| OPT-08 | Low | The scooter Motor and Display hot receive paths now use `recvinto()` and reusable integer buffers. Other ESP-NOW consumers still use `recv()` and allocate received packet objects. | Profile those slower consumers before changing them; preserve their source-specific latest-packet and timeout behavior. |
| OPT-09 | Low | `Mode.tick()` reads each throttle through the compatibility `value` property every 100 ms, which performs another ADC read and builds a tuple after the 20 ms motor task has already refreshed the same throttles. | Reuse a recent cached scaled value or a shared snapshot once the freshness and mode-change behavior are verified. Measure the benefit before changing input timing. |
| OPT-10 | Medium | Each change in the motor-power arc still draws about 180 outline line segments through Python wrappers, and a changed LCD page is sent as a full 128-byte row. | Profile widget drawing and SPI flush separately on hardware. If drawing dominates, cache a framebuffer mask or reduce outline redraws while preserving the same pixels; if transfer dominates, consider bounded column updates. |
| OPT-11 | Measurement | The VESCs are configured to emit CAN Status 4 input-current data at 10 Hz, while Motor status ESP-NOW and the Display UI now target 20 Hz. Consecutive radio/UI cycles can therefore repeat one CAN current sample. | Compare end-to-end power age before increasing CAN rate. If needed, place Status 4 at 20 Hz and Status 1/5 at 10 Hz on both VESCs; measure CAN load and Display render latency. |

These are optimization work items; functional and safety findings are tracked
in `ISSUES.md`. In particular, OPT-07 should be considered together with
CHG-01, which concerns the correctness of charging detection.

**Code references:** OPT-03: `02_diy_display/escooter/main.py:680-699`;
OPT-05: `02_diy_display/rtc_datetime.py` and
`02_diy_display/escooter/main.py:1028-1036`; OPT-06:
`04_diy_automatic_power_control/main.py:152-181` and `:296-324`;
OPT-07: `02_diy_display/escooter/main.py:242-283` and
`02_diy_display/bms_jbd.py:236-244`; OPT-08:
`03_diy_lights_board/main.py` and `04_diy_automatic_power_control/main.py`;
OPT-09:
`01_diy_main_board/mode.py:44-67` and
`01_diy_main_board/throttle.py:25-38`; OPT-10:
`02_diy_display/widgets/widget_motor_power.py` and
`02_diy_display/lcd/lcd_st7565.py`; OPT-11:
`01_diy_main_board/VESC/readme.md` and
`01_diy_main_board/escooter/main.py:319-336`.

## Review update — 2026-10-05

OPT-07 through OPT-11 are based on source inspection; no target radio, heap,
ADC or timing measurements were taken. The current host suite passed 42 tests,
including buffered ASCII parsing, LCD page-diff behavior, and `MAIN` charging
entry. An earlier updater review passed `bash -n scripts/update_firmware.sh`.
The host suite does not establish the timing or heap benefit on hardware.

## Boundaries

The underlying CAN driver's `recv()` API supplies its received frame object;
that allocation is outside this Python layer. This document covers only
allocations and redraw work controlled by this firmware.

## Target validation required before accepting further work

- Measure Motor Board 20 ms worst-case/jitter and heap behavior with one and
  two VESCs under representative CAN traffic.
- Confirm Lights Board ESP-NOW behavior under radio bursts on target hardware.
