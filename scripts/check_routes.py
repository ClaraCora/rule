import csv
import ipaddress
import json
from fnmatch import fnmatchcase
from pathlib import Path


def matches(host, kind, pattern):
    if kind == 'DOMAIN':
        return host == pattern
    if kind == 'DOMAIN-SUFFIX':
        return host == pattern or host.endswith('.' + pattern)
    if kind == 'DOMAIN-KEYWORD':
        return pattern in host
    if kind == 'DOMAIN-WILDCARD':
        return fnmatchcase(host, pattern)
    return False


def check_routes(root, sources, files, combined):
    base = 'https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/'
    lookups = {base + s['path']: (s['type'], files[n]) for n, s in sources.items()
               if n not in ('Binance', 'Cryptocurrency')}
    lookups[base + 'Finance/CryptoCombined.list'] = ('RULE-SET', combined)
    for name in ('DomesticSupplement', 'FitnessPlus'):
        lookups[name] = ('RULE-SET', (root / 'Local' / (name + '.list')).read_bytes())
    expected = json.loads(Path(__file__).with_name('cases.json').read_text())
    remaining = set(expected)
    addresses = {}
    for host in expected:
        try:
            addresses[host] = ipaddress.ip_address(host)
        except ValueError:
            continue
    with (root / 'Local/PublicRules.inc').open() as f:
        reader = csv.reader(f)
        for kind, value, policy, *_ in reader:
            if kind == 'FINAL':
                if any(reader):
                    raise ValueError('unreachable rules after FINAL')
                remaining = {host for host in remaining if expected[host] != value}
                break
            if kind == 'RULE-SET' and value == 'LAN':
                continue
            if kind in ('RULE-SET', 'DOMAIN-SET'):
                if value not in lookups:
                    raise ValueError(f'unknown or duplicate routing reference: {value}')
                typ, data = lookups.pop(value)
                if typ != kind:
                    raise ValueError(f'wrong format: {value}')
                rules = data.decode('utf-8-sig').splitlines()
            else:
                rules = [kind + ',' + value]
            for rule in rules:
                rule = rule.strip().lower()
                if not rule or rule.startswith(('#', ';', '//')):
                    continue
                if kind == 'DOMAIN-SET':
                    test = 'DOMAIN-SUFFIX' if rule.startswith('.') else 'DOMAIN'
                    pattern = rule.lstrip('.')
                else:
                    test, _, pattern = rule.partition(',')
                    test = test.upper()
                if test in ('IP-CIDR', 'IP-CIDR6'):
                    network = ipaddress.ip_network(pattern.partition(',')[0], strict=False)
                    hits = [h for h in addresses.keys() & remaining if addresses[h] in network]
                elif test.startswith('DOMAIN'):
                    hits = [h for h in remaining - addresses.keys() if matches(h, test, pattern)]
                else:
                    continue
                for host in hits:
                    if expected[host] != policy:
                        raise ValueError(f'route changed for {host}: {policy}')
                    remaining.remove(host)
    if remaining:
        raise ValueError(f'no matching rules for {sorted(remaining)}')
    if lookups:
        raise ValueError(f'missing routing references: {sorted(lookups)}')
