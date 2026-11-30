from fixtures.graph_case.entry import accept


def ordinary_input():
    return accept(3)


def rejects_boolean():
    return not accept(True)
