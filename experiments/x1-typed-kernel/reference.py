"""Typed leaf anti-unification pilot, fixed AST topology; no external deps."""
import json
import platform
import statistics
import time


def generalize(left, right):
    if len(left) != len(right):
        raise ValueError('arity')
    tokens, bindings, seen = [], [], {}
    for a, b in zip(left, right):
        if a[0] != b[0]:
            raise ValueError('type')
        if a == b:
            tokens.append((0, a[0], a[1]))
        else:
            key = (a, b)
            if key not in seen:
                seen[key] = len(bindings)
                bindings.append(key)
            tokens.append((1, a[0], seen[key]))
    return tokens, bindings


def expand(tokens, bindings, side):
    return tuple((kind, value) if tag == 0 else bindings[value][side]
                 for tag, kind, value in tokens)


def fixture(i):
    a, b = i % 997, i % 991 + 1000
    return ((0, a), (0, a), (1, 2), (0, 3)), ((0, b), (0, b), (1, 2), (0, 4))


def run(cases):
    checksum = 0
    for left, right in cases:
        tokens, bindings = generalize(left, right)
        if expand(tokens, bindings, 0) != left or expand(tokens, bindings, 1) != right:
            raise AssertionError('round trip')
        if tokens[0] != tokens[1] or len(bindings) != 2:
            raise AssertionError('repeated pair sharing')
        checksum += len(bindings) + sum(tag + kind + value for tag, kind, value in tokens)
    return checksum


def main():
    for left, right in [(((0, 1),), ((1, 1),)), ((), ((0, 1),))]:
        try:
            generalize(left, right)
        except ValueError:
            continue
        raise AssertionError('accepted invalid input')
    cases = [fixture(i) for i in range(50000)]
    expected = run(cases)
    timings = []
    for _ in range(5):
        start = time.perf_counter()
        if run(cases) != expected:
            raise AssertionError('checksum')
        timings.append((time.perf_counter() - start) * 1000)
    print(json.dumps({'cases': len(cases), 'round_trip_checks_per_run': 2 * len(cases),
                      'invalid_inputs_rejected': 2, 'checksum': expected,
                      'median_ms': round(statistics.median(timings), 3),
                      'samples_ms': [round(t, 3) for t in timings],
                      'python': platform.python_version(), 'machine': platform.machine()}))


if __name__ == '__main__':
    main()
