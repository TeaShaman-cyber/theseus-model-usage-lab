"""Synthetic local worker; never connects outside loopback."""
import http.client
import os
import sys
from contextlib import closing
from fence import dispatch_once, AlreadyReserved


def main():
    directory_fd, port, identity, digest, mode = sys.argv[1:]
    fd = int(directory_fd)
    def send():
        if mode == "before":
            os._exit(71)
        with closing(http.client.HTTPConnection("127.0.0.1",int(port),timeout=2)) as conn:
            conn.request("POST","/",body=b"synthetic request")
            with closing(conn.getresponse()) as response:
                if response.status != 200:
                    raise RuntimeError("unexpected status")
        if mode == "after":
            os._exit(72)
        print("SENT")
    try:
        dispatch_once(fd,identity,digest,send)
    except AlreadyReserved:
        print("BLOCKED")
        return 3
    finally:
        os.close(fd)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
