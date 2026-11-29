"""Keep caller-visible unit state separate from Rudicore's shared drivers."""
from __future__ import annotations
from os.path import normcase
from weakref import WeakSet, WeakValueDictionary
_owners: WeakValueDictionary = WeakValueDictionary()
_states: WeakSet = WeakSet()
_CONFIGURATION = {'ADC': {'GAIN': 1, 'SAMPLINGRATE': 8}, 'Color': {'GAIN': 4, 'INTEGRATIONTIME': 50}, 'TOF': {'SENSITIVITY': 'Default', 'MEASURINGINTERVAL': 1000, 'SAMPLINGRATE': 33, 'INCLUDETIMESTAMPS': False}}
_REINITIALIZE = {'TOF', 'ENVII', 'VMeter', 'AMeter'}
_ROLLER_PARAMETERS = {'SETMODE': ('MODE', 1), 'SETSPEED': ('SPEED', 0), 'SETPOS': ('POS', 0), 'SETOUTPUT': ('OUTPUT', 0)}

def invalidate_hub_states(port: str) -> None:
    """Forget firmware initialization after a scan or serial resynchronization."""
    port = normcase(str(port))
    for state in list(_states):
        if state.key[0] == port:
            state.initialized = False
            _owners.pop(state.key, None)

class HubUnitState:

    def __init__(self, unit):
        self.unit = unit
        self.key = (normcase(str(unit.parent.port)), unit.prefix)
        self.initialized = False
        self.configuration = dict(_CONFIGURATION.get(unit.prefix, {}))
        self.arguments = {}
        self.channel = 0
        self.voltage_range = 5
        _states.add(self)

    def before_select(self) -> None:
        if self.unit.prefix == 'MLX90640' and _owners.get(self.key) is not self:
            response = self.unit.parent.execute('>System.ScanI2C()\n', timeout=10.0)
            if response == '-':
                raise RuntimeError('Could not reset the shared MLX90640 calibration')

    def activate(self, command: str) -> None:
        """Restore only settings, never replay motor/output/calibration actions."""
        if _owners.get(self.key) is self:
            return
        _owners.pop(self.key, None)
        if command.upper().startswith('INITIALIZE('):
            return
        unit = self.unit
        if hasattr(unit, 'initialize') and (not self.initialized or unit.prefix in _REINITIALIZE):
            self._send('Initialize()')
        if self.configuration:
            self._send(f'Configure({unit._params(**self.configuration)})')
        if unit.prefix == 'GP8403':
            self._send(f'SetVoltageRange({self.voltage_range})')
            self._send(f'SetChannel({self.channel})')
        self.initialized = True
        _owners[self.key] = self

    def _send(self, command: str) -> None:
        response = self.unit.parent.execute(f'>{self.unit.prefix}.{command}\n')
        expected = str(self.channel) if command.startswith('SetChannel(') else ''
        if response != expected:
            raise RuntimeError(f'Could not restore {self.unit.prefix} on PaHUB port {self.unit.port}: {command}')

    def parameters(self, command: str, params: dict) -> dict:
        """Fill omitted firmware arguments from this unit, not the previous one."""
        params = {key.upper(): value for (key, value) in params.items() if value is not None}
        prefix = self.unit.prefix
        if prefix == 'PbHUB' and command in {'ANALOGREAD', 'DIGITALREAD', 'ANALOGWRITE', 'DIGITALWRITE'}:
            values = {'PORT': 0, 'DATALINE': 'A', 'VALUE': 0}
            values.update(self.arguments)
            values.update(params)
            if not isinstance(values['PORT'], int) or values['PORT'] not in range(6):
                raise ValueError('PbHUB port must be from 0 through 5')
            values['DATALINE'] = str(values['DATALINE']).upper()
            if values['DATALINE'] not in {'A', 'B'}:
                raise ValueError('PbHUB dataline must be A or B')
            if not isinstance(values['VALUE'], int) or not 0 <= values['VALUE'] <= 255:
                raise ValueError('PbHUB value must be an integer from 0 through 255')
            if command == 'DIGITALWRITE':
                values['VALUE'] = min(values['VALUE'], 1)
            return values
        if prefix == 'Roller' and command in _ROLLER_PARAMETERS:
            (key, default) = _ROLLER_PARAMETERS[command]
            value = params.get(key, self.arguments.get(key, default))
            if key == 'MODE' and value not in range(1, 5):
                raise ValueError('Roller mode must be from 1 through 4')
            if key == 'OUTPUT' and value not in (0, 1):
                raise ValueError('Roller output must be 0 or 1')
            params[key] = value
        return params

    def remember(self, command: str, args: tuple, params: dict, response: str) -> None:
        if response == '-':
            _owners.pop(self.key, None)
            self.initialized = False
            return
        prefix = self.unit.prefix
        if command == 'INITIALIZE':
            if prefix in {'ADC', 'Color'}:
                self.configuration = dict(_CONFIGURATION[prefix])
            elif prefix == 'TOF':
                self.configuration['SENSITIVITY'] = 'Default'
            elif prefix == 'GP8403':
                self.voltage_range = 5
            self.initialized = True
            _owners.pop(self.key, None)
        elif command == 'CONFIGURE' and self.configuration:
            self.configuration.update(params)
        elif prefix == 'ADC' and command == 'GETNTCTEMP':
            self.configuration.update(GAIN=4, SAMPLINGRATE=8)
        elif prefix == 'TOF' and command == 'ACQUIRETOBUFFER':
            self.configuration.update(params)
            for (key, maximum) in (('MEASURINGINTERVAL', 100000), ('SAMPLINGRATE', 50)):
                if not 0 < int(self.configuration[key]) < maximum:
                    self.configuration[key] = _CONFIGURATION['TOF'][key]
        elif prefix == 'GP8403' and args:
            if command == 'SETCHANNEL':
                self.channel = args[0]
            elif command == 'SETVOLTAGERANGE':
                self.voltage_range = args[0]
        elif prefix in {'PbHUB', 'Roller'}:
            self.arguments.update(params)
