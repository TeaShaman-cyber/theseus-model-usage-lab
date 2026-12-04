"""Local synthetic worker; no model, network or external inputs."""
import json
from pathlib import Path
import sys
import time



def main():
    directory = Path(sys.argv[1])
    mode = sys.argv[2]
    with (directory/'entered').open('x') as stream:
        stream.write('synthetic\n')
    if mode == 'fail':
        return 7
    if mode == 'timeout':
        time.sleep(20)
    if mode == 'observe':
        time.sleep(2)
    if mode != 'empty':
        with (directory/'response.json').open('x') as stream:
            json.dump({'synthetic': True, 'value': 42}, stream)
    if mode == 'after':
        time.sleep(20)
    return 0


if __name__ == '__main__':
    sys.exit(main())
