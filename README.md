# Rudipy

Rudipy is a Python library for communicating with M5Stack devices running the Rudicore-M5 firmware. It automatically detects connected hardware and dynamically generates Python functions for the available sensors, units and peripherals.

## Getting started

### 1. Flash the M5Stack firmware

The open-source firmware is available in the
[Rudicore-M5 repository](https://github.com/rudimesh/Rudicore-M5).

The easiest way to install the firmware is using the
[Web Flasher](https://rudimesh.github.io/Rudicore-M5/webflasher.html).

Connect the M5Stack via USB and follow the instructions in your browser. No additional flashing software or hardware is required.

### 2. Install rudipy

```bash
pip install git+https://github.com/rudimesh/rudipy.git
```

### 3. Basic usage

Import the library and scan for connected devices:

```python
import rudipy as rp

rp.scan()
```

The scan automatically detects connected devices and units and displays a list of dynamically generated Python functions.

These functions can be copied directly from the console output and used in your Python code.

For example, to read the distance measured by a Time-of-Flight (TOF) sensor:

```python
print(rp.m5stack.TOF.get_distance())
```

### 4. Using the scan cache

To avoid performing a hardware scan every time your script starts, the functions can be generated from the cached scan results:

```python
rp.scan(from_cache=True)
```

Whenever the hardware configuration changes, perform a regular scan to update the cache:

```python
rp.scan()
```

### 5. Using multiple M5Stacks

Multiple M5Stack devices connected to the same computer can be accessed individually using their friendly names.

The friendly name can be configured on the M5Stack under:

**M5Status → Service → Friendly name**

For example:

```python
print(rp.m5stacks.Albert.TOF.get_distance())
rp.m5stacks.Vera.Speaker.beep()
```

## Supported units

To display a list of supported units and their corresponding I2C addresses, use:

```python
rp.info()
```

## Support and feedback

For questions, bug reports and feature requests, please use the GitHub Issues section of this repository.
