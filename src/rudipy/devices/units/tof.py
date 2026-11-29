from __future__ import annotations
from dataclasses import dataclass, field
from math import isfinite

from ...utils.logger import logger
from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class TOFUnit(BaseUnit):
    """Driver for the M5Stack TOF Unit."""

    prefix: str = "TOF"
    _buffer_sample_count: int | None = field(default=None, init=False, repr=False)
    _hub_buffer: list[str] | None = field(default=None, init=False, repr=False)
    _configuration_known: bool = field(default=False, init=False, repr=False)
    _sensitivity: str = field(default="Default", init=False, repr=False)
    _measuring_interval: int = field(default=1000, init=False, repr=False)
    _sampling_rate: int = field(default=33, init=False, repr=False)
    _include_timestamps: bool = field(default=False, init=False, repr=False)

    @expose_in_info()
    def get_distance(self) -> float | None:
        """Return the measured distance in millimetres."""
        resp = self._call("GetDistance")
        try:
            return float(resp)
        except ValueError:
            return None

    def acquire_to_buffer(
        self,
        measuring_interval: int | None = None,
        sampling_rate: int | None = None,
    ) -> int:
        with self.parent.transaction():
            self._hub_buffer = None
            self._buffer_sample_count = None
            resp = self._call(
                "AcquireToBuffer",
                MEASURINGINTERVAL=measuring_interval,
                SAMPLINGRATE=sampling_rate,
                timeout=120.0,
            )
            count = int(resp)
            if count < 0:
                raise RuntimeError(f"Invalid TOF acquisition count: {resp!r}")
            self._buffer_sample_count = count
            self._configuration_known = False
            state = self._get_hub_state()
            if state is not None:
                # Firmware has one buffer for all TOFs. Save it before another
                # unit can acquire, including timestamps for either read method.
                try:
                    self._hub_buffer = self._get_buffer_lines(True)
                    # GetBuffer changes a firmware setting. Keep the caller's
                    # configuration while retaining timestamped data locally.
                    if not state.configuration["INCLUDETIMESTAMPS"]:
                        if self._call("Configure", **state.configuration) != "":
                            raise RuntimeError("Could not restore TOF configuration after buffering")
                except Exception:
                    self._hub_buffer = None
                    self._buffer_sample_count = None
                    raise
            return count

    def configure(
        self,
        sensitivity: str | None = None,
        measuring_interval: int | None = None,
        sampling_rate: int | None = None,
        include_timestamps: bool | None = None,
    ) -> str:
        """Update TOF configuration while retaining unspecified settings."""

        if not self._configuration_known:
            self._load_configuration()

        next_sensitivity = sensitivity if sensitivity is not None else self._sensitivity
        next_interval = (
            measuring_interval
            if measuring_interval is not None
            else self._measuring_interval
        )
        next_rate = sampling_rate if sampling_rate is not None else self._sampling_rate
        next_timestamps = (
            include_timestamps
            if include_timestamps is not None
            else self._include_timestamps
        )
        if next_sensitivity not in {"Default", "LongRange", "HighAccuracy"}:
            raise ValueError("sensitivity must be Default, LongRange, or HighAccuracy")
        if (
            isinstance(next_interval, bool)
            or not isinstance(next_interval, int)
            or not 1 <= next_interval < 100000
        ):
            raise ValueError("measuring_interval must be an integer from 1 through 99999")
        if (
            isinstance(next_rate, bool)
            or not isinstance(next_rate, int)
            or not 1 <= next_rate < 50
        ):
            raise ValueError("sampling_rate must be an integer from 1 through 49")
        if not isinstance(next_timestamps, bool):
            raise TypeError("include_timestamps must be a bool")

        response = self._call(
            "Configure",
            SENSITIVITY=next_sensitivity,
            MEASURINGINTERVAL=next_interval,
            SAMPLINGRATE=next_rate,
            INCLUDETIMESTAMPS=next_timestamps,
        )
        if response == "":
            self._sensitivity = next_sensitivity
            self._measuring_interval = next_interval
            self._sampling_rate = next_rate
            self._include_timestamps = next_timestamps
            self._configuration_known = True
        return response

    def initialize(self) -> str:
        """Initialize the unit."""

        response = self._call("Initialize")
        self._configuration_known = False
        return response

    def get_configuration(self) -> list[str]:
        """Return configuration lines from the device."""
        return self._exec_lines("GetConfiguration()")

    def _load_configuration(self) -> None:
        """Read the firmware configuration before applying a partial update."""

        values: dict[str, str] = {}
        for line in self.get_configuration():
            key, separator, value = line.partition("=")
            if not separator:
                raise RuntimeError(f"Invalid TOF configuration line: {line!r}")
            values[key.strip().upper()] = value.strip()
        try:
            sensitivity = values["SENSITIVITY"]
            interval = int(values["MEASURINGINTERVAL"])
            rate = int(values["SAMPLINGRATE"])
            timestamp_value = values["INCLUDETIMESTAMPS"].lower()
        except (KeyError, ValueError) as exc:
            raise RuntimeError("Incomplete TOF configuration response") from exc
        if timestamp_value not in {"true", "false", "1", "0"}:
            raise RuntimeError("Invalid TOF timestamp configuration response")
        timestamps = timestamp_value in {"true", "1"}
        self._sensitivity = sensitivity
        self._measuring_interval = interval
        self._sampling_rate = rate
        self._include_timestamps = timestamps
        self._configuration_known = True

    def _get_buffer_lines(self, include_timestamps: bool) -> list[str]:
        """Return buffer lines from the device."""

        if self._hub_buffer is not None:
            if include_timestamps:
                return list(self._hub_buffer)
            return [line.split(",", 1)[1].strip() for line in self._hub_buffer]
        if self._get_hub_state() is not None and self._buffer_sample_count is None:
            raise RuntimeError("Call acquire_to_buffer() on this TOF before reading its buffer")

        param = self._params(INCLUDETIMESTAMPS=include_timestamps)
        cmd = f">{self.prefix}.GetBuffer({param})\n"

        lines: list[str] = []
        with self.parent.transaction():
            self._select_hub_port()
            self.parent._write_command(cmd)
            saw_eof = False
            while True:
                line = self.parent._read_response_line()
                if line == "-":
                    raise RuntimeError("Rudicore rejected TOF.GetBuffer")
                if not saw_eof:
                    if line == "EOF":
                        saw_eof = True
                        continue
                    if line == "":
                        raise RuntimeError("TOF buffer ended before EOF marker")
                    lines.append(line)
                    continue
                if line != "":
                    self.parent._needs_resync = True
                    raise RuntimeError("Unexpected data after TOF EOF marker")
                break

        if self._buffer_sample_count is not None and len(lines) != self._buffer_sample_count:
            raise RuntimeError(
                "TOF buffer sample count does not match the last acquisition "
                f"({len(lines)} != {self._buffer_sample_count})"
            )

        return lines

    def get_buffer(self) -> list[float]:
        """Return buffered values as floats."""

        values: list[float] = []
        for line in self._get_buffer_lines(False):
            try:
                value = float(line)
            except ValueError as exc:
                raise RuntimeError(f"Invalid TOF buffer value: {line!r}") from exc
            if not isfinite(value):
                raise RuntimeError(f"Invalid TOF buffer value: {line!r}")
            values.append(value)

        return values

    def get_buffer_with_timestamps(self) -> list[tuple[float, float]]:
        """Return buffered values including timestamps."""

        result: list[tuple[float, float]] = []
        for line in self._get_buffer_lines(True):
            parts = line.split(",", 1)
            if len(parts) != 2:
                raise RuntimeError(f"Invalid timestamped TOF buffer value: {line!r}")
            try:
                ts = float(parts[0].strip())
                val = float(parts[1].strip())
            except ValueError as exc:
                raise RuntimeError(
                    f"Invalid timestamped TOF buffer value: {line!r}"
                ) from exc
            if not isfinite(ts) or not isfinite(val):
                raise RuntimeError(f"Invalid timestamped TOF buffer value: {line!r}")
            result.append((ts, val))

        return result

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            TOFUnit.get_distance,
            TOFUnit.acquire_to_buffer,
            TOFUnit.configure,
            TOFUnit.initialize,
            TOFUnit.get_configuration,
            TOFUnit.get_buffer,
            TOFUnit.get_buffer_with_timestamps,
        ]

        lines = ["TOF unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
