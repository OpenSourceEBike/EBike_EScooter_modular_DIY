import time
import framebuf
from machine import Pin, SPI, PWM

# --- Bias commands (per datasheet) ---
BIAS_7 = 0xA3  # 1/7
BIAS_9 = 0xA2  # 1/9

class ST7565(framebuf.FrameBuffer):
  def __init__(
    self,
    spi,
    cs: Pin,
    dc: Pin,
    rst: Pin,
    *,
    width=128,
    height=64,
    colstart=4,            # CP driver uses colstart=4 for your board
    resistor_ratio=0x20,   # CP snippet sets 0x20
    initial_contrast=0,    # CP snippet sets contrast to 0 after init
    use_adc_reverse=True,  # CP uses A1
    use_com_normal=True,   # CP uses C0
    use_bias_1_7=True,     # CP uses A3
  ):
    self.spi = spi
    self.cs = cs
    self.dc = dc
    self.rst = rst
    self.width = int(width)
    self.height = int(height)

    # Pins
    self.cs.init(Pin.OUT, value=1)
    self.dc.init(Pin.OUT, value=0)
    self.rst.init(Pin.OUT, value=1)

    # Framebuffer (pages of 8 rows)
    self.pages = self.height // 8
    self.buf = bytearray(self.width * self.pages)
    super().__init__(self.buf, self.width, self.height, framebuf.MONO_VLSB)
    self._dirty = True
    self._cmd_buf = bytearray(1)
    self._page_views = tuple(
      memoryview(self.buf)[page * self.width:(page + 1) * self.width]
      for page in range(self.pages)
    )
    self._sent_buf = bytearray(len(self.buf))
    self._sent_page_views = tuple(
      memoryview(self._sent_buf)[page * self.width:(page + 1) * self.width]
      for page in range(self.pages)
    )
    self._sent_valid = False

    # State (mirrors CP defaults)
    self._contrast = max(0, min(int(initial_contrast), 63))
    self._bias = BIAS_7 if use_bias_1_7 else BIAS_9
    self._reverse = False
    self._colstart = colstart & 0x7F
    self._res_ratio = 0x20 if (resistor_ratio < 0x20 or resistor_ratio > 0x27) else resistor_ratio
    self._start_line = 0
    self._adc_reverse = bool(use_adc_reverse)   # A1
    self._com_normal  = bool(use_com_normal)    # C0

    # Init HW matching the CP sequence you posted
    self._hw_init()

  # ---------- low-level ----------
  def reset(self):
    self.rst(0); time.sleep_ms(20)
    self.rst(1); time.sleep_ms(20)

  def cmd(self, c):
    self.cs(0); self.dc(0)
    self._cmd_buf[0] = c & 0xFF
    self.spi.write(self._cmd_buf)
    self.cs(1)

  def data(self, b):
    self.cs(0); self.dc(1)
    self.spi.write(b)
    self.cs(1)

  # FrameBuffer mutators do not report whether pixels changed.  Marking the
  # display dirty here lets the UI avoid an entire SPI refresh when no widget
  # drew anything during its current pass.
  def fill(self, *args):
    result = super().fill(*args)
    self._dirty = True
    return result

  def fill_rect(self, *args):
    result = super().fill_rect(*args)
    self._dirty = True
    return result

  def rect(self, *args):
    result = super().rect(*args)
    self._dirty = True
    return result

  def pixel(self, *args):
    result = super().pixel(*args)
    if len(args) >= 3:
      self._dirty = True
    return result

  def blit(self, *args):
    result = super().blit(*args)
    self._dirty = True
    return result

  def line(self, *args):
    result = super().line(*args)
    self._dirty = True
    return result

  def hline(self, *args):
    result = super().hline(*args)
    self._dirty = True
    return result

  def vline(self, *args):
    result = super().vline(*args)
    self._dirty = True
    return result

  def _hw_init(self):
    self.reset()
    self.cmd(0xAE)                                   # display OFF
    self.cmd(self._bias)                             # A3 (1/7) or A2 (1/9)
    self.cmd(0xA1 if self._adc_reverse else 0xA0)    # ADC select: A1 matches CP
    self.cmd(0xC0 if self._com_normal else 0xC8)     # COM scan:  C0 matches CP
    self.cmd(0x40 | (self._start_line & 0x3F))       # start line

    # Power-up sequence (CP adds length bytes; we do delays)
    self.cmd(0x2C); time.sleep_ms(50)                # VC on
    self.cmd(0x2E); time.sleep_ms(50)                # VR on
    self.cmd(0x2F); time.sleep_ms(10)                # VF on

    # Operating voltage (regulator resistor ratio)
    self.cmd(self._res_ratio)                        # 0x20..0x27; CP uses 0x20

    self.cmd(0xAF)                                   # display ON
    self.cmd(0xA4)                                   # follow RAM (not all points on)

    # Initial contrast (CP sends 0 after 0x81)
    self._write_contrast(self._contrast)

  # ---------- public controls ----------
  @property
  def reverse(self):
    return self._reverse

  @reverse.setter
  def reverse(self, state: bool):
    self._reverse = bool(state)
    self.cmd(0xA7 if self._reverse else 0xA6)  # invert display

  def invert(self, enable: bool = True):
    """Hardware invert (A7/A6): whites <-> blacks without touching RAM."""
    self.reverse = bool(enable)

  def clear(self, show: bool = True):
    """Clear the framebuffer to black and optionally flush to the panel."""
    self.fill(0)
    if show:
      self.show()

  @property
  def contrast(self) -> int:
    return self._contrast

  @contrast.setter
  def contrast(self, value: int):
    self._contrast = max(0, min(int(value), 63))
    self._write_contrast(self._contrast)

  def _write_contrast(self, level: int):
    self.cmd(0x81)                 # electronic volume set
    self.cmd(level & 0x3F)         # 0..63

  @property
  def bias(self) -> int:
    return self._bias

  @bias.setter
  def bias(self, bias_cmd: int):
    if bias_cmd not in (BIAS_7, BIAS_9):
      raise ValueError("bias must be BIAS_7 or BIAS_9")
    self._bias = bias_cmd
    self.cmd(self._bias)

  def set_adc(self, reverse: bool):
    self._adc_reverse = bool(reverse)
    self.cmd(0xA1 if self._adc_reverse else 0xA0)

  def set_com_scan(self, normal: bool):
    self._com_normal = bool(normal)
    self.cmd(0xC0 if self._com_normal else 0xC8)

  def set_resistor_ratio(self, rr: int):
    rr = 0x20 if (rr < 0x20 or rr > 0x27) else rr
    self._res_ratio = rr
    self.cmd(self._res_ratio)

  def set_start_line(self, line: int):
    self._start_line = line & 0x3F
    self.cmd(0x40 | self._start_line)

  def set_colstart(self, colstart: int):
    self._colstart = colstart & 0x7F

  def set_orientation(self, *, adc_reverse=None, com_reverse=None):
    """
    Optional helper to flip X/Y if you need it later.
    CP 'working' init is adc_reverse=True, com_reverse=False.
    """
    if adc_reverse is not None:
      self.set_adc(bool(adc_reverse))
    if com_reverse is not None:
      # com_reverse=True -> use C8, i.e., normal=False
      self.set_com_scan(not bool(com_reverse))

  def show(self, force=False):
    """
    Flush the framebuffer only after a drawing operation changed it.

    ``force`` exists for diagnostics and for callers that explicitly need a
    refresh even without a framebuffer mutation.
    """
    if not force and not self._dirty:
      return False
    off = self._colstart & 0x7F
    hi = 0x10 | ((off >> 4) & 0x0F)
    lo = 0x00 | (off & 0x0F)
    sent_any = False
    for page in range(self.pages):
      page_data = self._page_views[page]
      sent_page = self._sent_page_views[page]
      if not force and self._sent_valid and page_data == sent_page:
        continue
      self.cmd(0xB0 | page)  # page address
      self.cmd(hi)           # high column (with offset)
      self.cmd(lo)           # low column  (with offset)
      self.data(page_data)
      sent_page[:] = page_data
      sent_any = True
    self._sent_valid = True
    self._dirty = False
    return sent_any


# -------- Wrapper with PWM backlight (same public API you used) -------------
class LCD:
  def __init__(
    self,
    spi_clk_pin,
    spi_mosi_pin,
    chip_select_pin,
    command_pin,
    reset_pin,
    backlight_pin,
    spi_clock_frequency,
    *,
    spi_id=1,            # SPI(1) is common on ESP32
    colstart=4,          # CP working config for your board
    resistor_ratio=0x20,
    initial_contrast=0,
    use_adc_reverse=True,   # A1
    use_com_normal=True,    # C0
    use_bias_1_7=True,      # A3
    backlight_inverted=True,  # many boards: 0=ON
  ):
    # SPI (MISO not needed)
    self.spi = SPI(
      spi_id,
      baudrate=spi_clock_frequency,
      polarity=0,
      phase=0,
      sck=Pin(spi_clk_pin),
      mosi=Pin(spi_mosi_pin),
      miso=None,
    )

    cs  = Pin(chip_select_pin, Pin.OUT, value=1)
    dc  = Pin(command_pin,     Pin.OUT, value=0)
    rst = Pin(reset_pin,       Pin.OUT, value=1)

    self._display = ST7565(
      self.spi, cs, dc, rst,
      width=128, height=64,
      colstart=colstart,
      resistor_ratio=resistor_ratio,
      initial_contrast=initial_contrast,
      use_adc_reverse=use_adc_reverse,
      use_com_normal=use_com_normal,
      use_bias_1_7=use_bias_1_7,
    )

    # Backlight PWM (10 kHz). Invert if your board uses 0=ON.
    self._bl_inverted = bool(backlight_inverted)
    self._backlight = PWM(Pin(backlight_pin))
    self._backlight.freq(10_000)
    self.backlight_pwm(0.5)

    # Defaults: no extra flips here, stays as A1/C0 like CP working 
    self._display.contrast = initial_contrast  # start at 0; adjust later as needed
    self._display.set_orientation(adc_reverse=True, com_reverse=False)

  @property
  def display(self) -> ST7565:
    return self._display  # FrameBuffer with .show()

  def backlight_pwm(self, duty_cycle_percent=0.5):
    """
    Set backlight brightness (0.0..1.0). If inverted, 0.0 = full ON.
    """
    if self._bl_inverted:
      duty_cycle_percent = 1.0 - duty_cycle_percent
    self._backlight.duty_u16(int(duty_cycle_percent * 65535))

  @property
  def framebuf(self):
    # expose the internal FrameBuffer
    return self._display

  def show(self):
    # flush to LCD
    self._display.show()

  def invert(self, enable: bool = True):
    """Invert display pixels using ST7565 hardware invert."""
    self._display.invert(enable)

  def clear(self, show: bool = True):
    """Clear the screen (framebuffer) and optionally .show()."""
    self._display.clear(show)
