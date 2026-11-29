from __future__ import annotations
from dataclasses import dataclass
from importlib import import_module
from typing import Callable, Iterable, TYPE_CHECKING
import keyword
if TYPE_CHECKING:
    from .units.base import BaseUnit
from ..utils.logger import logger

def _validate_address(address: int) -> None:
    if isinstance(address, bool) or not isinstance(address, int):
        raise TypeError('address must be an integer')
    if not 0 <= address <= 255:
        raise ValueError('address must be from 0x00 through 0xFF')

def _validate_unit_key(key: str) -> None:
    if not isinstance(key, str) or not key.isidentifier() or keyword.iskeyword(key) or key.startswith('_'):
        raise ValueError('key must be a public Python identifier, not a keyword')

@dataclass(frozen=True)
class UnitSpec:
    """A lazy builtin import or an external factory accepting ``parent=``.

    The original four positional fields retain their meaning. Extensions can
    instead supply ``unit_class=`` with a BaseUnit class or factory.
    """
    module: str | None = None
    class_name: str | None = None
    key: str = ''
    log_label: str = ''
    unit_class: Callable[..., BaseUnit] | None = None

    def __post_init__(self) -> None:
        _validate_unit_key(self.key)
        if self.unit_class is not None:
            if not callable(self.unit_class):
                raise TypeError('unit_class must be a class or callable factory')
            if self.module is not None or self.class_name is not None:
                raise ValueError('use unit_class or module/class_name, not both')
        elif not (isinstance(self.module, str) and self.module and isinstance(self.class_name, str) and self.class_name):
            raise ValueError('provide unit_class or both module and class_name')
        if not isinstance(self.log_label, str):
            raise TypeError('log_label must be a string')
        if not self.log_label:
            object.__setattr__(self, 'log_label', self.key)

    def create(self, parent: object) -> BaseUnit:
        factory = self.unit_class
        if factory is None:
            module = import_module(self.module, __package__)
            factory = getattr(module, self.class_name)
        return factory(parent=parent)
I2C_UNIT_REGISTRY: dict[int, tuple[UnitSpec, ...]] = {41: (UnitSpec('.units.tof', 'TOFUnit', 'TOF', 'TOF unit'),), 242: (UnitSpec('.units.color', 'ColorUnit', 'Color', 'Color unit'),), 16: (UnitSpec('.units.internal_magnetometer', 'BMM150Unit', 'internal_magnetometer', 'BMM150 unit'),), 104: (UnitSpec('.units.internal_accelerometer', 'AccelerometerUnit', 'internal_accelerometer', 'IMU accelerometer'), UnitSpec('.units.internal_gyroscope', 'GyroscopeUnit', 'internal_gyroscope', 'IMU gyroscope')), 38: (UnitSpec('.units.scales', 'ScalesUnit', 'Scales', 'Scales unit'),), 51: (UnitSpec('.units.thermal', 'ThermalUnit', 'MLX90640', 'MLX90640 unit'),), 64: (UnitSpec('.units.ina226', 'INA226Unit', 'INA226', 'INA226 unit'),), 88: (UnitSpec('.units.sgp30', 'SGP30Unit', 'SGP30', 'SGP30 unit'),), 102: (UnitSpec('.units.kmeter', 'KMeterUnit', 'KMeter', 'KMeter unit'),), 87: (UnitSpec('.units.ultrasonic', 'UltraSonicUnit', 'UltraSonic', 'UltraSonic unit'),), 97: (UnitSpec('.units.pbhub', 'PbHUBUnit', 'PbHUB', 'PbHUB unit'),), 90: (UnitSpec('.units.ncir', 'NCirUnit', 'NCir', 'NCir unit'),), 118: (UnitSpec('.units.envii', 'EnvIIUnit', 'ENVII', 'ENVII unit'),), 72: (UnitSpec('.units.adc', 'ADCUnit', 'ADC', 'ADC unit'),), 96: (UnitSpec('.units.dac', 'DACUnit', 'DAC', 'DAC unit'),), 95: (UnitSpec('.units.gp8403', 'GP8403Unit', 'GP8403', 'GP8403 unit'),), 94: (UnitSpec('.units.faces_encoder', 'FacesEncoderUnit', 'FacesEncoder', 'FacesEncoder unit'),), 89: (UnitSpec('.units.ext_encoder', 'ExtEncoderUnit', 'ExtEncoder', 'ExtEncoder unit'),), 240: (UnitSpec('.units.vmeter', 'VMeterUnit', 'VMeter', 'VMeter unit'),), 241: (UnitSpec('.units.ameter', 'AMeterUnit', 'AMeter', 'AMeter unit'),), 112: (UnitSpec('.units.pahub', 'PaHUBUnit', 'PaHUB', 'PaHUB unit'),), 100: (UnitSpec('.units.roller', 'RollerUnit', 'Roller', 'Roller unit'),), 82: (UnitSpec('.units.joystick', 'JoystickUnit', 'Joystick', 'Joystick unit'),), 83: (UnitSpec('.units.accel', 'AccelUnit', 'ACCEL', 'ACCEL unit'), UnitSpec('.units.uv', 'UVUnit', 'UV', 'UV unit')), 115: (UnitSpec('.units.sen0322', 'SEN0322Unit', 'SEN0322', 'SEN0322 unit'),), 210: (UnitSpec('.units.esp32adc', 'ESP32ADCUnit', 'ESP32ADC', 'ESP32ADC'),), 211: (UnitSpec('.units.speaker', 'SpeakerUnit', 'Speaker', 'Speaker'),), 209: (UnitSpec('.units.gpio', 'GPIOUnit', 'GPIO', 'GPIO'),), 208: (UnitSpec('.units.daq', 'DAQUnit', 'DAQ', 'DAQ'),), 212: (UnitSpec('.units.system', 'SystemUnit', 'System', 'System'),)}

def _key_owner(key: str, *, excluding: int | None=None) -> int | None:
    for (registered_address, specs) in I2C_UNIT_REGISTRY.items():
        if registered_address == excluding:
            continue
        if any((spec.key == key for spec in specs)):
            return registered_address
    return None

def register_unit(address: int, unit_class: Callable[..., BaseUnit], *, key: str, log_label: str | None=None) -> UnitSpec:
    """Add a mapping for future scans/registrations; unit keys are global.

    Other keys at the same address are retained. A key already owned by this or
    another address must first be replaced or unregistered. Existing wrappers
    are not changed; rescan or explicitly register the address to apply a new
    mapping.
    """
    _validate_address(address)
    spec = UnitSpec(key=key, log_label=key if log_label is None else log_label, unit_class=unit_class)
    owner = _key_owner(key)
    if owner is not None:
        if owner == address:
            raise ValueError(f'Unit {key!r} is already registered at 0x{address:02X}; use replace_unit()')
        raise ValueError(f'Unit key {key!r} is already owned by address 0x{owner:02X}; unregister it before assigning it to another address')
    existing = I2C_UNIT_REGISTRY.get(address, ())
    I2C_UNIT_REGISTRY[address] = (*existing, spec)
    return spec

def replace_unit(address: int, unit_class: Callable[..., BaseUnit], *, key: str, log_label: str | None=None) -> UnitSpec:
    """Replace exactly one existing address/key mapping, retaining its order."""
    _validate_address(address)
    _validate_unit_key(key)
    other_owner = _key_owner(key, excluding=address)
    if other_owner is not None:
        raise ValueError(f'Unit key {key!r} is also registered at 0x{other_owner:02X}; remove the conflicting mapping before replacement')
    existing = I2C_UNIT_REGISTRY.get(address, ())
    for (index, old) in enumerate(existing):
        if old.key == key:
            spec = UnitSpec(key=key, log_label=old.log_label if log_label is None else log_label, unit_class=unit_class)
            I2C_UNIT_REGISTRY[address] = (*existing[:index], spec, *existing[index + 1:])
            return spec
    raise KeyError(f'No unit {key!r} registered at 0x{address:02X}')

def unregister_unit(address: int, *, key: str) -> UnitSpec:
    """Remove exactly one address/key mapping and return the removed spec."""
    _validate_address(address)
    _validate_unit_key(key)
    existing = I2C_UNIT_REGISTRY.get(address, ())
    for spec in existing:
        if spec.key == key:
            remaining = tuple((item for item in existing if item.key != key))
            if remaining:
                I2C_UNIT_REGISTRY[address] = remaining
            else:
                del I2C_UNIT_REGISTRY[address]
            return spec
    raise KeyError(f'No unit {key!r} registered at 0x{address:02X}')

def _validate_attachment(container: object, key: str, *, replace: bool=False) -> None:
    _validate_unit_key(key)
    if any((key in cls.__dict__ or key in getattr(cls, '__dataclass_fields__', {}) for cls in type(container).__mro__)):
        raise ValueError(f'Unit key {key!r} conflicts with a container attribute')
    if key in container.units:
        if not replace:
            raise ValueError(f'Unit {key!r} is already attached; use replace=True')
    elif hasattr(container, key):
        raise ValueError(f'Unit key {key!r} conflicts with a container attribute')

def _attach_unit(container: object, key: str, unit: object, *, replace: bool=False) -> object:
    _validate_attachment(container, key, replace=replace)
    setattr(container, key, unit)
    container.units[key] = unit
    return unit

def _register_unit_spec(parent: object, container: object, address: int, spec: UnitSpec) -> object:
    existing = container.units.get(spec.key)
    existing_address = getattr(existing, '_registry_address', None)
    if existing_address is not None and existing_address != address:
        raise ValueError(f'Unit key {spec.key!r} from address 0x{address:02X} conflicts with address 0x{existing_address:02X} in this topology')
    unit = spec.create(parent)
    setattr(unit, '_registry_address', address)
    _attach_unit(container, spec.key, unit, replace=True)
    return unit

def register_i2c_units(parent: object, container: object, addresses: Iterable[int], *, hub: object | None=None, port: int | None=None) -> list[object]:
    """Create unit wrapper objects for known I2C addresses."""
    registered: list[object] = []
    for addr in addresses:
        for spec in I2C_UNIT_REGISTRY.get(addr, ()):
            unit = _register_unit_spec(parent, container, addr, spec)
            unit._i2c_unit = (addr < 128 or addr in {240, 241, 242}) and spec.key not in {'PaHUB', 'internal_accelerometer', 'internal_gyroscope', 'internal_magnetometer'}
            registered.append(unit)
            if hub is not None and port is not None:
                setattr(unit, 'hub', hub)
                setattr(unit, 'port', port)
            name = getattr(parent, 'name', 'device')
            if hub is not None and port is not None:
                logger.debug(f'Found {spec.key} unit on {name} PaHUB port {port}')
            else:
                logger.debug(f'Found {spec.log_label} on {name}')
    return registered
