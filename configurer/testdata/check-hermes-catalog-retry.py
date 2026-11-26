"""Exercise the embedded plugin without a network, Hermes install or credentials."""
import io
import runpy
import time
from pathlib import Path
from email.message import Message
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.error import HTTPError


class Profile:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


urlopen = Mock(side_effect=[TimeoutError(), io.BytesIO(b'{"data":[{"id":"slow"}]}')])
modules = {
    'providers': SimpleNamespace(register_provider=lambda p: None),
    'providers.base': SimpleNamespace(ProviderProfile=Profile),
    'hermes_cli.config': SimpleNamespace(get_env_value=lambda k: 'fixture', read_user_config_raw=lambda: {}, save_config=lambda c: None),
    'hermes_cli.urllib_security': SimpleNamespace(open_credentialed_url=urlopen),
}
with patch.dict('sys.modules', modules), patch.object(time, 'sleep'):
    profile = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'hermes-models/__init__.py'))['profile']
    assert profile.fetch_models() == ['slow'], 'transient timeout did not recover'
    assert min(call.kwargs['timeout'] for call in urlopen.call_args_list) >= 60
    assert profile.fetch_models() == ['slow'] and urlopen.call_count == 2
    urlopen.side_effect = HTTPError(profile.models_url, 403, 'Forbidden', Message(), None)
    assert profile.fetch_models(api_key='different') == [] and urlopen.call_count == 3
print('PASS: slow discovery, timeout recovery, repeated lookup, non-retried 403')
