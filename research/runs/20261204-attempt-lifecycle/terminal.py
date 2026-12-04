"""Independent local process receipt; never a model quality verdict."""
import json
import os
from pathlib import Path
import sys


FIELDS = {'SERVICE_RESULT': 'service_result', 'EXIT_CODE': 'exit_code', 'EXIT_STATUS': 'exit_status'}


def record(directory, env):
    data = {field: env.get(key) for key, field in FIELDS.items()}
    directory = Path(directory)
    temp = directory / 'process-terminal.tmp'
    dest = directory / 'process-terminal.json'
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, 'w') as stream:
            json.dump(data, stream, sort_keys=True)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temp, dest)
    finally:
        temp.unlink()
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def classify(terminal, response_exists):
    if response_exists:
        return 'RESPONSE_PRESENT_UNVERIFIED'
    return 'NO_RESPONSE_RECEIPT' if isinstance(terminal, dict) and terminal.get('service_result') else 'UNKNOWN'


if __name__ == '__main__':
    record(Path(sys.argv[1]), os.environ)
