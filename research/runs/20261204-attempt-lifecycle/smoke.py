"""Bounded local systemd experiment; no provider dispatch."""
import json
from pathlib import Path
import subprocess
import tempfile
import time
import uuid

from terminal import classify

ROOT = Path(__file__).resolve().parent


def wait_for(path, seconds=12):
    deadline = time.monotonic() + seconds
    while not path.exists():
        if time.monotonic() >= deadline:
            raise TimeoutError(path.name)
        time.sleep(.05)


def run_case(mode):
    with tempfile.TemporaryDirectory(prefix='mul-lifecycle-') as tmp:
        directory = Path(tmp)
        unit = 'mul-custody-' + uuid.uuid4().hex
        command = ['systemd-run', '--user', '--wait', '--collect', '--unit='+unit,
                   '--property=Type=exec', '--property=RuntimeMaxSec=5s',
                   '--property=TimeoutStopSec=2s',
                   f'--property=ExecStopPost=/usr/bin/python3 -B {ROOT}/terminal.py {directory}',
                   '/usr/bin/python3', '-B', str(ROOT/'synthetic.py'), str(directory), mode]
        client = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        observer_killed = False
        try:
            wait_for(directory/'entered')
            if mode == 'observe':
                client.kill()
                client.wait(timeout=2)
                observer_killed = True
            wait_for(directory/'process-terminal.json')
            terminal = json.loads((directory/'process-terminal.json').read_text())
            response = directory/'response.json'
            value = json.loads(response.read_text()) if response.exists() else None
            client.wait(timeout=3)
            row = dict(mode=mode, observer_killed=observer_killed, terminal=terminal,
                       response=value, classification=classify(terminal,response.exists()))
            expected = {'observe': ('success', True), 'empty': ('success', False),
                        'fail': ('exit-code', False), 'timeout': ('timeout', False), 'after': ('timeout', True)}[mode]
            assert (terminal['service_result'], response.exists()) == expected, row
            if mode == 'observe':
                assert value == {'synthetic': True, 'value': 42}
                assert client.returncode == -9
            return row
        finally:
            if client.poll() is None:
                client.kill()
                client.wait(timeout=2)
            subprocess.run(['systemctl', '--user', 'stop', unit], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=6)


if __name__ == '__main__':
    print(json.dumps({'status':'PASS','cases':[run_case(mode) for mode in ('observe','empty','fail','timeout','after')]},indent=2))
