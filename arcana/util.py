"""Small generic helpers."""


def chunks(seq: list, size: int):
    """Successive slices of seq with at most `size` items."""
    for i in range(0, len(seq), size):
        yield seq[i:i + size]


def consume(generator):
    """Run a generator to the end and return its return value."""
    while True:
        try:
            next(generator)
        except StopIteration as stop:
            return stop.value
