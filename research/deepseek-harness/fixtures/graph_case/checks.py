def check(value):
    return numeric(value) and value >= 0


def numeric(value):
    return isinstance(value, (int, float))
