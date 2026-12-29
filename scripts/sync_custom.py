import argparse
import ipaddress
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from email.utils import parsedate_to_datetime
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from upstream import DOMAIN, UNSAFE, apply_overrides, declared_total, entries, project

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'snapshot/2026-12-18/Surge'
CUSTOM = ROOT / 'custom'
OUTPUT = CUSTOM / 'Surge'
SOURCES = json.loads((CUSTOM / 'sources.json').read_text())
COMBINED = OUTPUT / 'Finance/CryptoCombined.list'
MEDIA_AWS = {'Netflix_domain-set', 'Netflix_rule-set', 'Disney', 'HBO', 'GlobalMedia_domain-set', 'GlobalMedia_rule-set'}
SHARED_AWS = {
    'us-west-2.amazonaws.com',
    'execute-api.us-east-1.amazonaws.com',
    'execute-api.ap-southeast-1.amazonaws.com',
    's3-ap-southeast-1.amazonaws.com',
    'cognito-identity.us-east-1.amazonaws.com',
    'mobileanalytics.us-east-1.amazonaws.com',
}
LIMIT = 2_000_000


def render(name, source, lines, updated):
    header = [f'# NAME: {name}', f'# SOURCE: {source}']
    if updated:
        header.append(f'# UPSTREAM-UPDATED: {updated}')
    return ('\n'.join([*header, f'# TOTAL: {len(lines)}', *lines]) + '\n').encode()


def candidate(name, spec, data, previous):
    if 'format' not in spec:
        return filter_shared_rules(name, data)
    old = entries(previous)
    rules = project(name, spec, data, old)
    if 'overrides' in spec:
        apply_overrides(rules, CUSTOM / spec['overrides'], spec['url'])
    ordered = [line for line in old if line in rules] + sorted(rules.difference(old))
    updated = re.search(rb'^# UPDATED: (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\s*$', data, re.M)
    result = render(name.split('_')[0], spec['url'], ordered, updated[1].decode() if updated else None)
    return filter_shared_rules(name, result)


def crypto_union(files):
    rules = entries(files['Binance']) + entries(files['Cryptocurrency'])
    return render('CryptoCombined', 'Binance.list + Cryptocurrency.list', list(dict.fromkeys(rules)), None)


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
    if UNSAFE.search(text):
        raise ValueError('unexpected file format')
    rules = entries(data)
    declared_total(text, rules)
    old = set(entries(previous))
    now = set(rules)
    if not now or len(now) != len(rules) or len(now ^ old) > max(3, len(old) // 5):
        raise ValueError('empty, duplicate or excessive changes')
    small_addition = len(old) < 4 and old < now and len(now - old) == 1 and all(
        line.startswith(('DOMAIN,', 'DOMAIN-SUFFIX,')) for line in now - old)
    if len(now) < len(old) * 0.9 or (len(now) > len(old) * 1.25 and not small_addition):
        raise ValueError('unexpected size change')
    tag = 'UPSTREAM-UPDATED' if 'format' in SOURCES[name] else 'UPDATED'
    stamp = re.compile(r'^# ' + tag + r': (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)', re.M)
    before = stamp.search(previous.decode('utf-8-sig'))
    after = stamp.search(text)
    if before and (not after or after[1] < before[1]):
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
        if response.length:
            raise ValueError('incomplete or oversized response')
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


def retry_delay(error):
    if not isinstance(error, HTTPError):
        return 2
    header = (error.headers or {}).get('Retry-After')
    if not header:
        return 2 if error.code in (500, 502, 503, 504) else None
    if error.code not in (429, 503):
        return None
    try:
        if header.isdecimal():
            delay = int(header)
        else:
            delay = parsedate_to_datetime(header).timestamp() - time.time()
    except (TypeError, ValueError, OverflowError):
        return None
    return max(1, delay) if delay <= 30 else None


def download(url):
    try:
        return fetch(url)
    except (OSError, HTTPException) as exc:
        delay = retry_delay(exc)
        if delay is None:
            raise
        time.sleep(delay)
    return fetch(url)


def fetch_groups(sources, failures):
    groups = defaultdict(list)
    for name, spec in sources.items():
        groups[spec['url']].append(name)
    blocked = set()
    forbidden = set()
    for url, names in groups.items():
        parts = urlsplit(url)
        host = parts.hostname
        repo = (host, *parts.path.split('/')[1:3]) if host == 'raw.githubusercontent.com' else (host,)
        if host in blocked or repo in forbidden:
            failures.extend(names)
            continue
        try:
            raw = download(url)
        except (OSError, HTTPException, ValueError, OverflowError) as exc:
            if isinstance(exc, HTTPError):
                headers = exc.headers or {}
                limited = headers.get('Retry-After') or headers.get('X-RateLimit-Remaining') == '0'
                if exc.code == 429 or (exc.code == 403 and limited):
                    blocked.add(host)
                elif exc.code in (401, 403):
                    forbidden.add(repo)
            failures.extend(names)
            print(f'::warning::{", ".join(names)}: {exc}; retaining previous version')
            continue
        for name in names:
            yield name, raw


def refresh(files, sources):
    failures = []
    for name, raw in fetch_groups(sources, failures):
        spec = sources[name]
        try:
            data = candidate(name, spec, raw, files[name])
            if spec.get('preserve_rules'):
                check_preserved(name, data, files[name])
                continue
            current = validate(name, data, files[name])
            old = set(entries(files[name]))
            if current != old:
                print(f'{name}: +{len(current - old)}/-{len(old - current)}')
                files[name] = data
        except (OSError, ValueError, OverflowError) as exc:
            failures.append(name)
            print(f'::warning::{name}: {exc}; retaining previous version')
    urls = {spec['url'] for spec in sources.values()}
    print(f'Checked {len(sources) - len(failures)}/{len(sources)} lists from {len(urls)} distinct URLs')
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
    mode.add_argument('--check-upstreams', action='store_true')
    args = parser.parse_args()
    files = load()
    verify(files)
    if args.check_replacements:
        sources = {name: spec for name, spec in SOURCES.items() if spec.get('preserve_rules')}
        if not sources or refresh(files, sources):
            sys.exit('Replacement source check failed')
        print(f'Checked {len(sources)} replacement sources')
        return
    if not args.update and not args.check_upstreams:
        if COMBINED.read_bytes() != crypto_union(files):
            sys.exit('CryptoCombined is stale')
        print(f'Checked {len(files)} lists and the combined finance list')
        return
    failures = refresh(files, SOURCES)
    verify(files)
    if args.check_upstreams:
        if failures:
            sys.exit('Upstream check failed')
        return
    if len(failures) == len(files):
        sys.exit('All sources unavailable')
    outputs = {OUTPUT / SOURCES[name]['path']: data for name, data in files.items()}
    outputs[COMBINED] = crypto_union(files)
    for path, data in outputs.items():
        if path.read_bytes() != data:
            path.write_bytes(data)
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with Path(os.environ['GITHUB_STEP_SUMMARY']).open('a') as summary:
            summary.write(f'上游校验通过 {len(files) - len(failures)}/{len(files)} 份，{len(failures)} 份失败沿用上版。\n\n' + ', '.join(failures) + '\n')


if __name__ == '__main__':
    main()
