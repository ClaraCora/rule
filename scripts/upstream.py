import ipaddress
import re

DOMAIN = re.compile(r'[a-zA-Z0-9_-]+(?:\.[a-zA-Z0-9_-]+)*')
UNSAFE = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f]|^\s*\[|^\s*#!|<html|/Users/|-----BEGIN', re.M | re.I)
SURGE_KINDS = {'DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD', 'USER-AGENT', 'PROCESS-NAME',
               'URL-REGEX', 'IP-CIDR', 'IP-CIDR6', 'IP-ASN'}


def entries(data):
    text = data.decode('utf-8-sig')
    return [s.strip() for s in text.splitlines() if s.strip() and not s.lstrip().startswith(('#', ';', '//'))]


def declared_total(text, rules):
    total = re.search(r'^# TOTAL: (\d+)\s*$', text, re.M)
    if total and int(total[1]) != len(rules):
        raise ValueError('incomplete file')


def geo_rules(lines, domain_set):
    for value in lines:
        if value.startswith('regex:'):
            continue
        suffix = value.startswith('+.')
        host = value[2:] if suffix else value
        if not DOMAIN.fullmatch(host) or ('.' not in host and not suffix):
            raise ValueError('unexpected geo entry')
        if domain_set:
            yield ('.' if suffix else '') + host
        else:
            yield ('DOMAIN-SUFFIX,' if suffix else 'DOMAIN,') + host


def surge_rules(lines, domain_set, kinds, zones):
    suffixes = tuple('.' + zone for zone in zones)
    for line in lines:
        kind, _, value = line.partition(',')
        if kind not in SURGE_KINDS or not value:
            raise ValueError('unexpected Surge entry')
        if zones and (kind != 'DOMAIN' or not (value.lower() in zones or value.lower().endswith(suffixes))):
            continue
        if domain_set and kind in ('DOMAIN', 'DOMAIN-SUFFIX'):
            yield ('.' if kind == 'DOMAIN-SUFFIX' else '') + value
        elif not domain_set and kind in kinds:
            yield line


def project(name, spec, data, previous):
    text = data.decode('utf-8-sig')
    if UNSAFE.search(text):
        raise ValueError('unexpected upstream format')
    lines = entries(data)
    declared_total(text, lines)
    domain_set = spec['type'] == 'DOMAIN-SET'
    fmt = spec['format']
    if fmt == 'geo':
        rules = list(geo_rules(lines, domain_set))
    elif fmt == 'surge':
        category = spec.get('upstream_name', name.split('_')[0])
        if text.partition('\n')[0].rstrip('\r') != '# NAME: ' + category or not re.search(r'^# TOTAL: \d+\s*$', text, re.M):
            raise ValueError('unexpected Surge header')
        kinds = {rule.partition(',')[0] for rule in previous} if not domain_set else set()
        if 'sync_kinds' in spec:
            kinds.intersection_update(spec['sync_kinds'])
        rules = list(surge_rules(lines, domain_set, kinds, spec.get('exact_domain_zones', ())))
    elif fmt == 'cidr':
        rules = []
        for value in lines:
            network = ipaddress.ip_network(value)
            if spec.get('ipv4_only') and network.version == 6:
                continue
            kind = 'IP-CIDR6' if network.version == 6 else 'IP-CIDR'
            rules.append(f'{kind},{network},no-resolve')
    elif fmt == 'asn':
        if not all(value.isdecimal() for value in lines):
            raise ValueError('unexpected ASN entry')
        rules = [f'IP-ASN,{value},no-resolve' for value in lines]
    elif fmt == 'dnsmasq':
        rules = []
        for value in lines:
            directive, host, resolver = value.split('/')
            if directive != 'server=' or not DOMAIN.fullmatch(host) or '.' not in host:
                raise ValueError('unexpected dnsmasq entry')
            ipaddress.ip_address(resolver)
            rules.append('DOMAIN,' + host)
    else:
        raise ValueError('unknown upstream format')
    if not rules or len(rules) != len(set(rules)):
        raise ValueError('empty or duplicate upstream rules')
    return set(rules)


def apply_overrides(rules, path, url):
    header, *changes = path.read_text(encoding='utf-8').splitlines()
    if header != '# ' + url or not changes:
        raise ValueError('overrides do not match source')
    seen = set()
    for change in changes:
        op, rule = change[:1], change[1:]
        if not rule or op not in ('+', '-') or rule in seen:
            raise ValueError('invalid override')
        seen.add(rule)
        if op == '+':
            rules.add(rule)
        else:
            rules.discard(rule)
