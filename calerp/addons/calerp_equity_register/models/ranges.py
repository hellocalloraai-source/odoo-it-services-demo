"""Helpers for sets of distinctive share numbers, kept as sorted inclusive ranges."""


def normalize(ranges):
    out = []
    for a, b in sorted(ranges):
        if out and a <= out[-1][1] + 1:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def add(ranges, a, b):
    return normalize(list(ranges) + [(a, b)])


def overlaps(ranges, a, b):
    return any(x <= b and a <= y for x, y in ranges)


def contains(ranges, a, b):
    return any(x <= a and b <= y for x, y in normalize(ranges))


def subtract(ranges, a, b):
    out = []
    for x, y in ranges:
        if y < a or x > b:
            out.append((x, y))
            continue
        if x < a:
            out.append((x, a - 1))
        if y > b:
            out.append((b + 1, y))
    return out
