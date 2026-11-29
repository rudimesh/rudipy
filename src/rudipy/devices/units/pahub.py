from __future__ import annotations
from dataclasses import dataclass, field

from ...core import InfoText
from ..unit_registry import register_i2c_units
from .base import BaseUnit


class PaHUBPort:
    """Container for units connected to a PaHUB port."""

    def __init__(self, parent, hub: "PaHUBUnit", port: int):
        self.parent = parent
        self.hub = hub
        self.port = port
        self.units: dict[str, object] = {}

    def __getattr__(self, item: str) -> object:
        if item in self.units:
            return self.units[item]
        raise AttributeError(item)

    def __dir__(self):
        return sorted(set(super().__dir__()) | set(self.units.keys()))


@dataclass
class PaHUBUnit(BaseUnit):
    """Driver for the M5Stack PaHUB Unit."""

    prefix: str = "PaHUB"
    ports: dict[int, "PaHUBPort"] = field(default_factory=dict, init=False)

    def _get_port(self, port: int) -> "PaHUBPort":
        if port not in self.ports:
            self.ports[port] = PaHUBPort(parent=self.parent, hub=self, port=port)
            setattr(self, f"Port_{port}", self.ports[port])
        return self.ports[port]

    def _register_port_unit(self, port: int, addr: int) -> list[object]:
        port_obj = self._get_port(port)
        return register_i2c_units(self.parent, port_obj, [addr], hub=self, port=port)

    def set_port(self, port: int) -> str:
        """Select the active port."""

        return self._call("SetPort", PORT=port)

    def disable(self) -> str:
        """Disable the switch completely."""

        return self._call("Disable")

    def initialize(self) -> str:
        """Initialize the unit."""

        return self._call("Initialize")

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            PaHUBUnit.set_port,
            PaHUBUnit.disable,
            PaHUBUnit.initialize,
        ]

        lines = ["PaHUB unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
