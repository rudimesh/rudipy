from __future__ import annotations
from dataclasses import dataclass
from ...core import InfoText, expose_in_info
from .base import BaseUnit

@dataclass
class SystemUnit(BaseUnit):
    """Driver for Rudicore system commands."""
    prefix: str = 'SYSTEM'

    @expose_in_info(level='expert')
    def restart(self) -> None:
        """Request a reboot and mark the serial session unsynchronized.

        Rudicore restarts before it can return a normal reply. Call
        :meth:`M5StackDevice.resynchronize` after the device is ready before
        using any other unit command.
        """
        with self.parent.transaction():
            self._select_hub_port()
            self.parent._write_command(f'>{self.prefix}.Restart()\n')
            self.parent._needs_resync = True

    @expose_in_info()
    def bt_name(self) -> str:
        """Return the Bluetooth name."""
        return self._call('BTName')

    @expose_in_info()
    def friendly_name(self) -> str:
        """Return the configured friendly name."""
        return self._call('FriendlyName')

    @expose_in_info()
    def bt_address(self) -> str:
        """Return the Bluetooth MAC address."""
        return self._call('BTAddress')

    @expose_in_info(level='expert')
    def echo(self, text: str) -> str:
        """Round-trip text through Rudicore's delimiter-limited protocol.

        Text may not contain ``>``, ``,`` or ``)`` and may not start or end
        with whitespace. The firmware cannot represent those values faithfully.
        """
        if not isinstance(text, str):
            raise TypeError('text must be a string')
        if text != text.strip():
            raise ValueError('text may not start or end with whitespace')
        return self._call('Echo', TEXT=text)

    @expose_in_info()
    def get_connection_type(self) -> str:
        """Return the active connection type."""
        return self._call('GetConnectionType')

    @expose_in_info()
    def get_battery_level(self) -> int | str:
        """Return battery level percentage."""
        resp = self._call('GetBatteryLevel')
        try:
            return int(resp)
        except Exception:
            return resp

    @expose_in_info()
    def get_charging_status(self) -> str:
        """Return charging status."""
        return self._call('GetChargingStatus')

    @expose_in_info(level='expert')
    def display_on(self) -> str:
        """Turn the M5Stack display on."""
        return self._call('DisplayOn')

    @expose_in_info(level='expert')
    def display_off(self) -> str:
        """Turn the M5Stack display off."""
        return self._call('DisplayOff')

    @expose_in_info(level='expert')
    def scan_i2c(self) -> str:
        """Return the raw Rudicore I2C scan response."""
        return self._call('ScanI2C', timeout=10.0)

    @expose_in_info()
    def last_error(self, clear: bool=False) -> str:
        """Return the last Rudicore error, optionally clearing it first."""
        if clear:
            return self._exec('LastError(CLEAR)')
        return self._call('LastError')

    @expose_in_info(level='expert')
    def ports(self) -> list[str]:
        """Return remembered PaHUB port assignments.

        Firmware emits a fixed list whose final line is ``ENVII=...``; unlike
        ordinary multiline commands it does not append an empty terminator.
        """
        lines: list[str] = []
        with self.parent.transaction():
            self._select_hub_port()
            with self.parent._temporary_timeout(5.0):
                self.parent._write_command(f'>{self.prefix}.Ports()\n')
                while True:
                    line = self.parent._read_response_line()
                    if line == '-':
                        raise RuntimeError('Rudicore rejected System.Ports')
                    lines.append(line)
                    if line.startswith('ENVII='):
                        return lines

    def help(self) -> InfoText:
        methods = [SystemUnit.restart, SystemUnit.bt_name, SystemUnit.friendly_name, SystemUnit.bt_address, SystemUnit.echo, SystemUnit.get_connection_type, SystemUnit.get_battery_level, SystemUnit.get_charging_status, SystemUnit.display_on, SystemUnit.display_off, SystemUnit.scan_i2c, SystemUnit.last_error, SystemUnit.ports]
        lines = ['System functions:\n']
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ''
            name = method.__name__
            lines.append(f'*********** {name}() *********** \n\n {doc}\n\n')
        return InfoText('\n'.join(lines))
