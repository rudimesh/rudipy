"""Public unit extension API. Registration is explicit and process-wide."""
from .devices.unit_registry import UnitSpec, register_unit, replace_unit, unregister_unit

__all__ = ["UnitSpec", "register_unit", "replace_unit", "unregister_unit"]
