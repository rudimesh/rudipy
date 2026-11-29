from __future__ import annotations
from dataclasses import dataclass, field
from typing import ClassVar, Iterator
from ...core import InfoText, expose_in_info
from .base import BaseUnit

@dataclass
class ESP32ADCUnit(BaseUnit):
    """Driver for the ESP32 ADC virtual unit.

    Prefix: ESP32ADC
    """
    prefix: str = 'ESP32ADC'
    _VALID_PORTS: ClassVar[set[int]] = {35, 36}
    _TRIGGER_EVENTS: ClassVar[dict[str, str]] = {'ignore': 'IGNORE', 'low': 'LOW', 'high': 'HIGH', 'change': 'CHANGE', 'rising': 'RISING', 'falling': 'FALLING'}
    _ATTENUATIONS: ClassVar[dict[str, str]] = {'0db': '0dB', '2.5db': '2.5dB', '6db': '6dB', '11db': '11dB'}
    _buffer_config_version: int = field(default=0, init=False, repr=False)
    _acquired_buffer_config_version: int | None = field(default=None, init=False, repr=False)
    _byte_output: bool = field(default=False, init=False, repr=False)
    _both_channels: bool = field(default=False, init=False, repr=False)
    _sampling_rate: int = field(default=1000, init=False, repr=False)
    _sample_size: int = field(default=1000, init=False, repr=False)
    _measuring_interval: int = field(default=1000, init=False, repr=False)
    _TRIGGER_TIMEOUT_SECONDS: ClassVar[float] = 20.0
    _TIMEOUT_MARGIN_SECONDS: ClassVar[float] = 5.0

    @classmethod
    def _normalize_port(cls, port: int | str) -> int | str:
        if isinstance(port, int):
            if port in cls._VALID_PORTS:
                return port
        elif str(port).lower() == 'both':
            return 'Both'
        elif str(port) in ('35', '36'):
            return int(str(port))
        raise ValueError("Port must be 35, 36, or 'Both'")

    @classmethod
    def _normalize_trigger_event(cls, trigger_event: str) -> str:
        try:
            return cls._TRIGGER_EVENTS[trigger_event.lower()]
        except KeyError as e:
            raise ValueError('TriggerEvent must be one of IGNORE, LOW, HIGH, CHANGE, RISING, FALLING') from e

    @classmethod
    def _normalize_attenuation(cls, attenuation: str) -> str:
        try:
            return cls._ATTENUATIONS[attenuation.lower()]
        except KeyError as e:
            raise ValueError('Attenuation must be one of 0dB, 2.5dB, 6dB, 11dB') from e

    def initialize(self) -> str:
        """Initialize the ESP32 ADC pins."""
        return self._call('Initialize')

    @expose_in_info()
    def configure(self, port: int | str | None=None, attenuation: str | None=None, sampling_rate: int | None=None, sample_size: int | None=None, trigger_event: str | None=None) -> str:
        """Configure buffered acquisition: port, sampling rate, sample size, trigger and attenuation."""
        for (name, value, maximum) in (('sampling_rate', sampling_rate, 100000), ('sample_size', sample_size, 20000)):
            if value is not None and (isinstance(value, bool) or not isinstance(value, int) or (not 1 <= value <= maximum)):
                raise ValueError(f'{name} must be an integer from 1 to {maximum}')
        params = {'PORT': self._normalize_port(port) if port is not None else None, 'SAMPLINGRATE': sampling_rate, 'SAMPLESIZE': sample_size, 'TRIGGEREVENT': self._normalize_trigger_event(trigger_event) if trigger_event is not None else None}
        normalized_attenuation = self._normalize_attenuation(attenuation) if attenuation is not None else None
        with self.parent.transaction():
            response = self._call('ConfigureBufferedRead', **params)
            if response != '':
                return response
            self._remember_configuration(params)
            if normalized_attenuation is not None:
                return self.set_attenuation(normalized_attenuation)
            return response

    def _remember_configuration(self, params: dict[str, object]) -> None:
        """Remember successfully applied acquisition settings."""
        if any((params.get(key) is not None for key in ('PORT', 'SAMPLESIZE'))):
            self._buffer_config_version += 1
        if params.get('PORT') is not None:
            self._both_channels = params['PORT'] == 'Both'
        for (key, attribute) in (('SAMPLINGRATE', '_sampling_rate'), ('SAMPLESIZE', '_sample_size')):
            if params.get(key) is not None:
                setattr(self, attribute, max(1, int(params[key])))

    @expose_in_info(level='expert')
    def configure_buffered_read(self, port: int | str | None=None, sampling_rate: int | None=None, sample_size: int | None=None, trigger_event: str | None=None) -> str:
        """Compatibility alias for :meth:`configure`.

        Uses the firmware's ConfigureBufferedRead command.
        """
        return self.configure(port=port, sampling_rate=sampling_rate, sample_size=sample_size, trigger_event=trigger_event)

    @expose_in_info(level='expert')
    def set_attenuation(self, factor: str | None=None) -> str:
        """Set ADC attenuation, or restore the firmware default (11 dB) when omitted."""
        normalized = self._normalize_attenuation(factor) if factor is not None else None
        return self._call('SetAttenuation', FACTOR=normalized)

    @expose_in_info()
    def acquire_to_buffer(self, sampling_rate: int | None=None, sample_size: int | None=None, trigger_event: str | None=None, timeout: float | None=None) -> str:
        """Trigger acquisition into the internal buffer.

        Optional settings are applied with configure() immediately before
        acquisition.
        """
        with self.parent.transaction():
            if sampling_rate is not None or sample_size is not None or trigger_event is not None:
                configured = self.configure(sampling_rate=sampling_rate, sample_size=sample_size, trigger_event=trigger_event)
                if configured != '':
                    return configured
            configured_samples = self._sample_size * (2 if self._both_channels else 1)
            expected_timeout = configured_samples / self._sampling_rate + self._TRIGGER_TIMEOUT_SECONDS + self._TIMEOUT_MARGIN_SECONDS
            response = self._call('AcquireToBuffer', timeout=timeout if timeout is not None else expected_timeout)
            if response != '-':
                self._acquired_buffer_config_version = self._buffer_config_version
            return response

    def _read_available_sample_count(self) -> int:
        """Return a valid non-negative unread ADC sample count."""
        size_str = self._call('GetAvailableSampleCount')
        try:
            size = int(size_str)
        except ValueError as exc:
            raise ValueError(f"Invalid available ADC sample count '{size_str}'") from exc
        if size < 0:
            raise ValueError(f"Negative available ADC sample count '{size_str}'")
        return size

    def _ensure_buffer_config_unchanged(self) -> None:
        if self._acquired_buffer_config_version is not None and self._acquired_buffer_config_version != self._buffer_config_version:
            raise RuntimeError('ADC buffer configuration changed after acquisition; acquire new samples before downloading the buffer')

    def _mark_buffer_consumed(self) -> None:
        self._acquired_buffer_config_version = None

    @expose_in_info()
    def get_buffer_as_strings(self) -> list[str]:
        """Return unread buffered ADC samples as text lines."""
        with self.parent.transaction():
            self._ensure_buffer_config_unchanged()
            if self._read_available_sample_count() == 0:
                self._mark_buffer_consumed()
                return []
            lines = self._exec_lines('GetBuffer(FORMAT=STRING)')
            self._mark_buffer_consumed()
            return lines

    @expose_in_info(level='expert')
    def get_available_sample_count(self) -> int | str:
        """Return the number of unread buffered ADC samples."""
        resp = self._call('GetAvailableSampleCount')
        try:
            return int(resp)
        except Exception:
            return resp

    @expose_in_info()
    def get_buffer_as_bytes(self) -> bytes:
        """Return unread samples as two-byte words (twice the unread word count)."""
        with self.parent.transaction():
            self._ensure_buffer_config_unchanged()
            size = self._read_available_sample_count()
            if size == 0:
                self._mark_buffer_consumed()
                return b''
            data = self._exec_binary('GetBuffer(FORMAT=BYTE)', size=size * 2, timeout=10)
            self._mark_buffer_consumed()
            return data

    def _get_buffer_words(self) -> list[int]:
        """Read the binary buffer and decode it as big-endian 2-byte words."""
        data = self.get_buffer_as_bytes()
        if len(data) % 2 != 0:
            raise ValueError('ADC buffer byte count must be even')
        return [int.from_bytes(data[i:i + 2], byteorder='big') for i in range(0, len(data), 2)]

    @expose_in_info()
    def get_buffer_single_channel(self) -> list[int]:
        """Return buffered ADC data decoded as a list of two-byte sample words."""
        return self._get_buffer_words()

    @expose_in_info()
    def get_buffer_two_channels(self) -> tuple[list[int], list[int]]:
        """Return buffered ADC data decoded as separate channel word lists."""
        words = self._get_buffer_words()
        if len(words) % 2 != 0:
            raise ValueError('Two-channel ADC buffer must contain an even word count')
        return (words[0::2], words[1::2])

    def _stream_uses_bytes(self) -> bool:
        """Wire format for streaming, independent of single-value responses."""
        return True

    @expose_in_info(level='expert')
    def get_stream(self, max_samples: int | None=None, sample_timeout: float=5.0) -> Iterator[int | tuple[int, int]]:
        """Yield ADC samples until closed or until ``max_samples`` is reached.

        The generator owns the serial connection while active. Close it (or use
        ``max_samples``) to stop firmware streaming and consume its final reply.
        ADC streams always contain big-endian 16-bit words, independent
        of the text format used by GetValue. Two-channel items are (35, 36)
        tuples; the firmware's bit-12 marker on channel two is preserved.
        """
        if max_samples is not None and (isinstance(max_samples, bool) or max_samples < 0):
            raise ValueError('max_samples must be a non-negative integer or None')
        if sample_timeout <= 0:
            raise ValueError('sample_timeout must be positive')
        with self.parent.transaction():
            self._select_hub_port()
            byte_stream = self._stream_uses_bytes()
            self.parent._write_command(f'>{self.prefix}.GetStream()')
            with self.parent._temporary_timeout(max(sample_timeout, self._TRIGGER_TIMEOUT_SECONDS + self._TIMEOUT_MARGIN_SECONDS)):
                start_line = self.parent._read_response_line()
            if start_line == '-':
                raise RuntimeError('ADC stream trigger failed')
            if start_line != '':
                self.parent._needs_resync = True
                raise RuntimeError(f'Unexpected ADC stream start response: {start_line}')
            sample_count = 0
            self.parent._begin_stream()
            try:
                while max_samples is None or sample_count < max_samples:
                    if byte_stream:
                        data = self.parent._read_exact_bytes(4 if self._both_channels else 2, sample_timeout)
                        values = tuple((int.from_bytes(data[index:index + 2], byteorder='big') for index in range(0, len(data), 2)))
                        sample = values if self._both_channels else values[0]
                    else:
                        with self.parent._temporary_timeout(sample_timeout):
                            line = self.parent._read_response_line()
                        values = tuple((int(value) for value in line.split(',')))
                        expected_values = 2 if self._both_channels else 1
                        if len(values) != expected_values:
                            self.parent._needs_resync = True
                            raise RuntimeError(f'Malformed ADC stream sample: {line}')
                        sample = values if self._both_channels else values[0]
                    sample_count += 1
                    yield sample
            finally:
                self.parent._end_stream()
                if not self.parent._needs_resync:
                    if byte_stream:
                        self.parent.resynchronize(timeout=sample_timeout)
                    else:
                        self.parent._write_bytes(b'\n')
                        with self.parent._temporary_timeout(sample_timeout):
                            while self.parent._read_response_line() != '':
                                pass

    @expose_in_info()
    def get_value(self, port: int | str | None=None, timeout: float | None=None) -> float | int | tuple[float, float] | tuple[int, int] | str:
        """Get a single ADC reading in the configured text or byte format."""
        normalized_port = self._normalize_port(port) if port is not None else None
        effective_timeout = timeout if timeout is not None else self._TRIGGER_TIMEOUT_SECONDS + self._TIMEOUT_MARGIN_SECONDS
        if self._byte_output:
            both_channels = normalized_port == 'Both' if normalized_port is not None else self._both_channels
            data = self._exec_binary(f'GetValue({self._params(PORT=normalized_port)})', size=4 if both_channels else 2, timeout=effective_timeout)
            values = tuple((int.from_bytes(data[index:index + 2], byteorder='big') for index in range(0, len(data), 2)))
            return values if both_channels else values[0]
        resp = self._call('GetValue', PORT=normalized_port, timeout=effective_timeout)
        try:
            resp_split = resp.split(',')
            if len(resp_split) == 2:
                return (float(resp_split[0]), float(resp_split[1]))
            return float(resp)
        except Exception:
            return resp

    @expose_in_info(level='expert')
    def get_envelope(self, port: int | str | None=None, duration: int | None=None, timeout: float | None=None) -> tuple[float, float] | tuple[float, float, float, float] | str:
        """Read an ADC envelope for the configured or provided duration."""
        if duration is not None and duration <= 0:
            raise ValueError('Duration must be > 0')
        normalized_port = self._normalize_port(port) if port is not None else None
        delay = duration if duration is not None else self._measuring_interval
        resp = self._exec_delayed_read(f'GetEnvelope({self._params(PORT=normalized_port, DURATION=duration)})', delay, timeout=timeout if timeout is not None else self._TRIGGER_TIMEOUT_SECONDS + self._TIMEOUT_MARGIN_SECONDS)
        try:
            resp_split = resp.split(',')
            if len(resp_split) == 4:
                return (float(resp_split[0]), float(resp_split[1]), float(resp_split[2]), float(resp_split[3]))
            if len(resp_split) == 2:
                return (float(resp_split[0]), float(resp_split[1]))
        except Exception:
            pass
        return resp

    def help(self) -> InfoText:
        methods = [ESP32ADCUnit.initialize, ESP32ADCUnit.configure, ESP32ADCUnit.configure_buffered_read, ESP32ADCUnit.set_attenuation, ESP32ADCUnit.acquire_to_buffer, ESP32ADCUnit.get_buffer_as_strings, ESP32ADCUnit.get_available_sample_count, ESP32ADCUnit.get_buffer_as_bytes, ESP32ADCUnit.get_buffer_single_channel, ESP32ADCUnit.get_buffer_two_channels, ESP32ADCUnit.get_stream, ESP32ADCUnit.get_value, ESP32ADCUnit.get_envelope]
        methods = [getattr(self, method.__name__) for method in methods]
        lines = ['ESP32ADC functions:\n']
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ''
            name = method.__name__
            lines.append(f'*********** {name}() *********** \n\n {doc}\n\n')
        return InfoText('\n'.join(lines))
