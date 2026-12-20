# main.py — tiny on-device Python for Cardputer (MicroPython)

See micropython/README.md for full wiring notes and pin mapping.

```python
import machine
import time

# PIN MAP — adjust to your Cardputer schematic
PIN_LED     = 2
PIN_BAT_ADC = 1

led = machine.Pin(PIN_LED, machine.Pin.OUT)
bat = machine.ADC(machine.Pin(PIN_BAT_ADC))
bat.atten(machine.ADC.ATTN_11DB)

# Uncomment ONE to run:

# blink()
# read_battery()
hello_loop()

def blink(times=5, delay_ms=250):
    for _ in range(times):
        led.on();  time.sleep_ms(delay_ms)
        led.off(); time.sleep_ms(delay_ms)

def read_battery():
    print("battery ADC raw:", bat.read())

def hello_loop():
    for i in range(1, 11):
        print("hello", i)
        time.sleep_ms(500)
```
