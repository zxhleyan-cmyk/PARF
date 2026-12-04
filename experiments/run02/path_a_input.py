"""Load predicate signatures from an archived task bias."""
import re

def predicate_signatures(bias, *, exclude=()):
    signatures = {}
    for name, signature in re.findall(r'^type\((\w+),\(([^)]+)\)\)\.', bias, re.M):
        if name in exclude:
            continue
        fields = signature.removesuffix(',').split(',')
        if any(not field.strip() for field in fields):
            raise ValueError(f'Empty argument type in {name}')
        signatures[name] = [field.strip() for field in fields]
    if not signatures:
        raise ValueError("No predicate signatures found in task bias")
    return signatures
