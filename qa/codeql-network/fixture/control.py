"""Static controls only; never executed."""
from contextlib import ExitStack


def old(connection):
    connection.request("POST", "/")
    response = connection.getresponse()
    connection.close()
    return response


def owned(connection):
    with ExitStack() as resources:
        resources.callback(connection.close)
        response = connection.getresponse()
        resources.callback(response.close)
        return response.readline()


def negative(resources, response):
    resources.callback(response.readline)
    return response.close  # attribute read, not a call
