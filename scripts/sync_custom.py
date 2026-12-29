import argparse
import ipaddress
import json
import os
import re
import sys
import time
from collections import Counter
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'snapshot/2026-12-18/Surge'
CUSTOM = ROOT / 'custom'
OUTPUT = CUSTOM / 'Surge'
SOURCES = json.loads((CUSTOM / 'sources.json').read_text())
COMBINED = OUTPUT / 'Finance/CryptoCombined.list'
GEO = {'Cloudflare_domain-set': 'cloudflare', 'Cryptocurrency': 'category-cryptocurrency'}
GEO_BASE = 'https://raw.githubusercontent.com/666OS/rules/geo/site/'
MEDIA_AWS = {'Netflix_domain-set', 'Netflix_rule-set', 'Disney', 'HBO', 'GlobalMedia_domain-set', 'GlobalMedia_rule-set'}
SHARED_AWS = {
    'us-west-2.amazonaws.com',
    'execute-api.us-east-1.amazonaws.com',
    'execute-api.ap-southeast-1.amazonaws.com',
    's3-ap-southeast-1.amazonaws.com',
    'cognito-identity.us-east-1.amazonaws.com',
    'mobileanalytics.us-east-1.amazonaws.com',
}
DOMAIN = re.compile(r'[a-zA-Z0-9_-]+(?:\.[a-zA-Z0-9_-]+)*')
LIMIT = 2_000_000


def entries(data):
    text = data.decode('utf-8-sig')
    return [s.strip() for s in text.splitlines() if s.strip() and not s.lstrip().startswith(('#', ';', '//'))]


def render(name, source, lines):
    return ('\n'.join([f'# NAME: {name}', f'# SOURCE: {source}', f'# TOTAL: {len(lines)}', *lines]) + '\n').encode()


def convert_geo(name, data, url):
    result = []
    for value in entries(data):
        suffix = value.startswith('+.')
        host = value[2:] if suffix else value
        if not DOMAIN.fullmatch(host) or '.' not in host:
            raise ValueError('unexpected geo entry')
        if SOURCES[name]['type'] == 'DOMAIN-SET':
            result.append(('.' if suffix else '') + host)
        else:
            result.append(('DOMAIN-SUFFIX,' if suffix else 'DOMAIN,') + host)
    return render(name.split('_')[0], url, sorted(set(result)))


def crypto_union(files):
    rules = entries(files['Binance']) + entries(files['Cryptocurrency'])
    return render('CryptoCombined', 'Binance.list + Cryptocurrency.list', list(dict.fromkeys(rules)))


def declared_total(text, rules):
    total = re.search(r'^# TOTAL: (\d+)\s*$', text, re.M)
    if total and int(total[1]) != len(rules):
        raise ValueError('incomplete file')


def filter_shared_rules(name, data):
    if name != 'Whatsapp' and name not in MEDIA_AWS:
        return data
    rules = entries(data)
    if name == 'Whatsapp':
        excluded = {rule for rule in rules if rule.upper().startswith(('IP-CIDR,', 'IP-CIDR6,', 'IP-ASN,'))}
    elif SOURCES[name]['type'] == 'DOMAIN-SET':
        excluded = {rule for rule in rules if rule.lstrip('.').lower() in SHARED_AWS}
    else:
        excluded = {rule for rule in rules if rule.upper().startswith(('DOMAIN,', 'DOMAIN-SUFFIX,'))
                    and rule.split(',')[1].lower() in SHARED_AWS}
    if name == 'Netflix_rule-set':
        # AWS 将该地址单独列为 ROUTE53_RESOLVER。
        excluded.update(rule for rule in rules if rule.startswith('IP-CIDR,')
                        and rule.split(',')[1] in ('34.226.106.180', '34.226.106.180/32'))
    if not excluded:
        return data

    text = data.decode('utf-8-sig')
    declared_total(text, rules)
    if SOURCES[name]['type'] == 'DOMAIN-SET':
        counts = Counter('DOMAIN-SUFFIX' if rule.startswith('.') else 'DOMAIN' for rule in rules if rule not in excluded)
    else:
        counts = Counter(rule.split(',', 1)[0] for rule in rules if rule not in excluded)
    counts['TOTAL'] = sum(counts.values())
    metadata = re.compile(r'^# (TOTAL|DOMAIN(?:-SUFFIX)?|IP-CIDR6?|IP-ASN): \d+$')
    output = []
    for line in text.splitlines():
        if line.strip() in excluded:
            continue
        count = metadata.fullmatch(line)
        if count:
            if counts[count[1]]:
                output.append(f'# {count[1]}: {counts[count[1]]}')
            continue
        output.append(line)
    return ('\n'.join(output) + '\n').encode()


def validate(name, data, previous):
    text = data.decode('utf-8-sig')
    category = name.split('_')[0]
    if text.partition('\n')[0].rstrip('\r') != '# NAME: ' + category:
        raise ValueError('unexpected name')
    if re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f]|^\s*\[|^\s*#!|<html|/Users/|-----BEGIN', text, re.M | re.I):
        raise ValueError('unexpected file format')
    rules = entries(data)
    declared_total(text, rules)
    old = set(entries(previous))
    now = set(rules)
    if not now or len(now) != len(rules) or len(now ^ old) > max(3, len(old) // 5):
        raise ValueError('empty, duplicate or excessive changes')
    if len(now) < len(old) * 0.9 or len(now) > len(old) * 1.25:
        raise ValueError('unexpected size change')
    before = re.search(r'^# UPDATED: (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)', previous.decode('utf-8-sig'), re.M)
    after = re.search(r'^# UPDATED: (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)', text, re.M)
    if before and after and after[1] < before[1]:
        raise ValueError('older upstream version')
    domain_set = SOURCES[name]['type'] == 'DOMAIN-SET'
    kinds = {s.split(',')[0] for s in old} if not domain_set else set()
    for line in rules:
        if domain_set:
            host = line[1:] if line.startswith('.') else line
            if not DOMAIN.fullmatch(host) or ('.' not in host and line not in old):
                raise ValueError('invalid or new top-level domain')
            continue
        kind, _, value = line.partition(',')
        if kind not in kinds:
            raise ValueError('unexpected rule type')
        if kind in ('DOMAIN', 'DOMAIN-SUFFIX'):
            if not DOMAIN.fullmatch(value) or ('.' not in value and line not in old):
                raise ValueError('invalid or new top-level domain')
        elif kind in ('IP-CIDR', 'IP-CIDR6', 'IP-ASN'):
            target, _, flag = value.partition(',')
            if flag != 'no-resolve':
                raise ValueError('invalid resolver option')
            if kind == 'IP-ASN':
                if not target.isdecimal() or not 0 < int(target) < 2**32:
                    raise ValueError('invalid ASN')
            else:
                net = ipaddress.ip_network(target, strict=False)
                if net.version != (6 if kind == 'IP-CIDR6' else 4) or net.prefixlen == 0:
                    raise ValueError('invalid network')
        elif line not in old:
            raise ValueError('new keyword, regex, logical or client rule requires review')
    for line in old - now:
        if not domain_set and not line.startswith(('DOMAIN,', 'DOMAIN-SUFFIX,', 'IP-')):
            raise ValueError('removed client or pattern rule requires review')
    return now


def fetch(url):
    request = Request(url, headers={'User-Agent': 'SurgeRuleSync/1.0 (+https://github.com/ClaraCora/rule)'})
    with urlopen(request, timeout=20) as response:
        if response.status != 200 or urlsplit(response.url).hostname != urlsplit(url).hostname:
            raise ValueError('unexpected HTTP response')
        data = response.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError('response too large')
    return data


def load():
    return {k: (OUTPUT / spec['path']).read_bytes() for k, spec in SOURCES.items()}


def check_preserved(name, candidate, previous):
    validate(name, candidate, candidate)
    incoming, published = entries(candidate), entries(previous)
    if incoming == published:
        print(f'{name}: upstream matches current rules')
        return
    added = set(incoming) - set(published)
    removed = set(published) - set(incoming)
    print(f'::notice::{name}: upstream +{len(added)}/-{len(removed)}; retaining published rules')


def refresh(files, sources):
    blocked = set()
    failures = []
    for name, spec in sources.items():
        url = GEO_BASE + GEO[name] + '.txt' if name in GEO else spec['url']
        host = urlsplit(url).hostname
        if host in blocked:
            failures.append(name)
            continue
        try:
            data = fetch(url)
            if name in GEO or spec.get('format') == 'geo':
                data = convert_geo(name, data, url)
            data = filter_shared_rules(name, data)
            if spec.get('preserve_rules'):
                check_preserved(name, data, files[name])
            else:
                current = validate(name, data, files[name])
                if current != set(entries(files[name])):
                    files[name] = data
        except (OSError, HTTPException, ValueError, OverflowError) as exc:
            if isinstance(exc, HTTPError) and exc.code in (401, 403, 429):
                blocked.add(host)
            failures.append(name)
            print(f'::warning::{name}: {exc}; retaining previous version')
        if host.endswith('.pages.dev'):
            time.sleep(1)
    if failures:
        print(f'::warning::Retained {len(failures)} previous files: {", ".join(failures)}')
    return failures


def verify(files):
    from check_routes import check_routes
    if set(files) != {p.stem for p in ARCHIVE.glob('*.list')}:
        raise ValueError('incomplete source catalog')
    for name, data in files.items():
        if data != filter_shared_rules(name, data):
            raise ValueError(f'unfiltered shared rules: {name}')
        validate(name, data, data)
    check_routes(CUSTOM, SOURCES, files, crypto_union(files))


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--update', action='store_true')
    mode.add_argument('--check-replacements', action='store_true')
    args = parser.parse_args()
    files = load()
    verify(files)
    if args.check_replacements:
        sources = {name: spec for name, spec in SOURCES.items() if spec.get('preserve_rules')}
        if not sources or refresh(files, sources):
            sys.exit('Replacement source check failed')
        print(f'Checked {len(sources)} replacement sources')
        return
    if not args.update:
        if COMBINED.read_bytes() != crypto_union(files):
            sys.exit('CryptoCombined is stale')
        print(f'Checked {len(files)} lists and the combined finance list')
        return
    failures = refresh(files, SOURCES)
    verify(files)
    if len(failures) == len(files):
        sys.exit('All sources unavailable')
    for name, data in files.items():
        (OUTPUT / SOURCES[name]['path']).write_bytes(data)
    COMBINED.write_bytes(crypto_union(files))
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with Path(os.environ['GITHUB_STEP_SUMMARY']).open('a') as summary:
            summary.write(f'已检查 {len(files)} 份规则，{len(failures)} 份沿用上版。\n\n' + ', '.join(failures) + '\n')


if __name__ == '__main__':
    main()
