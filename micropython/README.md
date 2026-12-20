# On-device Python for the Cardputer (MicroPython)

NucleoOS Cardputer does not include MicroPython as a built-in runtime. If you want Python running **directly on the ESP32-S3** (driving the 240×135 screen, keyboard, battery, Wi‑Fi), flash MicroPython separately and put these scripts in `main.py`.

> ⚠️  Exact GPIO numbers depend on your Cardputer revision. Set the `PIN_*` constants below to match your board's schematic. The M5Stack Cardputer uses the M5StampS3 (ESP32-S3).

```python
# main.py  —  tiny on-device Python app (MicroPython)
import machine
import time

# ------------------------------------------------------------------
# PIN MAP — set these to your Cardputer's actual GPIOs
# ------------------------------------------------------------------
PIN_LED     = 2        # built-in status LED (verify)
PIN_BAT_ADC = 1        # battery voltage ADC (verify)
PIN_DISP_CS = 5        # ST7789 chip select (verify)
PIN_DISP_DC = 6        # ST7789 data/command (verify)
PIN_DISP_RST= 7        # ST7789 reset (verify)
PIN_DISP_BL = 8        # backlight (verify)

led = machine.Pin(PIN_LED, machine.Pin.OUT)
bat = machine.ADC(machine.Pin(PIN_BAT_ADC))
bat.atten(machine.ADC.ATTN_11DB)

# ------------------------------------------------------------------
# Tiny teaching programs — uncomment one to run
# ------------------------------------------------------------------

def blink(times=5, delay_ms=250):
    """Flash the LED — the 'hello world' of hardware."""
    for _ in range(times):
        led.on()
        time.sleep_ms(delay_ms)
        led.off()
        time.sleep_ms(delay_ms)

def read_battery():
    """Read raw battery ADC (0-4095). Convert to mV with your board's divider."""
    raw = bat.read()
    print("battery ADC raw:", raw)
    # approx_mv = raw * 3300 / 4095 * divider_ratio  # set divider per schematic
    return raw

def hello_loop():
    """Print a counter — shows the REPL is alive."""
    for i in range(1, 11):
        print("hello", i)
        time.sleep_ms(500)

# ------------------------------------------------------------------
# Choose what runs on boot:
# ------------------------------------------------------------------
# blink()
# read_battery()
hello_loop()
```

## Screen (ST7789)

The Cardputer screen is an SPI ST7789 (240×135). MicroPython ESP32-S3 has `framebuf` and community ST7789 drivers. Wire CS/DC/RST/BL/MOSI/SCK per your schematic, then:

```python
import machine, time
from st7789 import ST7789   # community driver; install via mip or copy to board

spi = machine.SPI(2, baudrate=40000000, polarity=1, phase=1,
                  sck=machine.Pin(PIN_DISP_SCK), mosi=machine.Pin(PIN_DISP_MOSI))
disp = ST7789(spi, 240, 135,
              reset=machine.Pin(PIN_DISP_RST, machine.Pin.OUT),
              dc=machine.Pin(PIN_DISP_DC, machine.Pin.OUT),
              cs=machine.Pin(PIN_DISP_CS, machine.Pin.OUT),
              backlight=machine.Pin(PIN_DISP_BL, machine.Pin.OUT))
disp.fill(0)
disp.text("Hello", 20, 60, 0xFFFF)  # white text
```

## Keyboard

The 56 keys are a matrix scanned by the STM32/keyboard controller on some revisions; on others they are direct GPIOs. Read them with `machine.Pin(...).value()` with pull-ups, or use the M5Stack Cardputer MicroPython library if available.

## Flash MicroPython

1. Download the ESP32-S3 MicroPython firmware (generic or a Cardputer build).
2. Erase & flash:
   ```
   esptool.py --port /dev/ttyUSB0 erase_flash
   esptool.py --port /dev/ttyUSB0 --baud 460800 write_flash -z 0x1000 micropython.bin
   ```
3. Copy `main.py` to the board (`mpremote` or WebREPL), then reset.

> ⚠️  Flashing MicroPython replaces NucleoOS. To go back, re-flash the NucleoOS firmware image from the web flasher.
