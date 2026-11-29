"""Rudipy interface library."""
from .core import expose_in_info, m5stacks, scan
from . import core as _core
from .registry import UnitSpec, register_unit, replace_unit, unregister_unit
from .devices.units.base import BaseUnit

def info():
    """Return this package's identity and available device mappings."""
    from .devices.unit_registry import I2C_UNIT_REGISTRY
    lines = [f'Build: {BUILD_NAME}', 'Available units:']
    for (address, specs) in sorted(I2C_UNIT_REGISTRY.items()):
        lines.append(f' - 0x{address:02X}: ' + ', '.join((spec.key for spec in specs)))
    return _core.InfoText('\n'.join(lines))

def __getattr__(name: str):
    if name == 'm5stack':
        return _core.m5stack
    raise AttributeError(name)
__all__ = ['BaseUnit', 'UnitSpec', 'register_unit', 'replace_unit', 'unregister_unit', 'scan', 'm5stack', 'm5stacks', 'expose_in_info', 'info']

def __dir__() -> list[str]:
    """Return a list of attributes for ``dir()`` calls."""
    return sorted(set(globals().keys()) | set(__all__))


BUILD_NAME = 'v0-1-0'

def configure():
    """Initialize device mappings for subsequent scans."""
    return None


configure()
__all__ += ["configure", "BUILD_NAME"]
