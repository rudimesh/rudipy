"""Builtin unit exports, resolved lazily to support lightweight extensions."""
from importlib import import_module
_UNIT_MODULES = {'BaseUnit': '.base', 'TOFUnit': '.tof', 'ScalesUnit': '.scales', 'ThermalUnit': '.thermal', 'SGP30Unit': '.sgp30', 'KMeterUnit': '.kmeter', 'UltraSonicUnit': '.ultrasonic', 'PbHUBUnit': '.pbhub', 'NCirUnit': '.ncir', 'EnvIIUnit': '.envii', 'ADCUnit': '.adc', 'DACUnit': '.dac', 'GP8403Unit': '.gp8403', 'ColorUnit': '.color', 'PaHUBUnit': '.pahub', 'RollerUnit': '.roller', 'JoystickUnit': '.joystick', 'FacesEncoderUnit': '.faces_encoder', 'ExtEncoderUnit': '.ext_encoder', 'BMM150Unit': '.internal_magnetometer', 'AccelerometerUnit': '.internal_accelerometer', 'GyroscopeUnit': '.internal_gyroscope', 'AccelUnit': '.accel', 'VMeterUnit': '.vmeter', 'AMeterUnit': '.ameter', 'SpeakerUnit': '.speaker', 'ESP32ADCUnit': '.esp32adc', 'GPIOUnit': '.gpio', 'SystemUnit': '.system', 'DAQUnit': '.daq', 'INA226Unit': '.ina226', 'UVUnit': '.uv', 'SEN0322Unit': '.sen0322', 'HelpUnit': '.help'}
__all__ = ['BaseUnit', 'TOFUnit', 'ScalesUnit', 'ThermalUnit', 'SGP30Unit', 'KMeterUnit', 'UltraSonicUnit', 'PbHUBUnit', 'NCirUnit', 'EnvIIUnit', 'ADCUnit', 'DACUnit', 'GP8403Unit', 'ColorUnit', 'PaHUBUnit', 'RollerUnit', 'JoystickUnit', 'FacesEncoderUnit', 'ExtEncoderUnit', 'AccelUnit', 'VMeterUnit', 'AMeterUnit', 'BMM150Unit', 'AccelerometerUnit', 'GyroscopeUnit', 'SpeakerUnit', 'ESP32ADCUnit', 'GPIOUnit', 'SystemUnit', 'DAQUnit', 'INA226Unit', 'UVUnit', 'SEN0322Unit', 'HelpUnit']

def __getattr__(name: str):
    if name not in _UNIT_MODULES:
        raise AttributeError(name)
    unit_class = getattr(import_module(_UNIT_MODULES[name], __name__), name)
    globals()[name] = unit_class
    return unit_class

def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
