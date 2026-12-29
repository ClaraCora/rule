import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import sync_custom as sync


class SyncTests(unittest.TestCase):
    def test_geo(self):
        data = b'client.example.org\n+.example.net\n'
        self.assertEqual(sync.project('Cryptocurrency', sync.SOURCES['Cryptocurrency'], data, []),
                         {'DOMAIN,client.example.org', 'DOMAIN-SUFFIX,example.net'})
        self.assertEqual(sync.project('Cloudflare_domain-set', sync.SOURCES['Cloudflare_domain-set'], data, []),
                         {'.example.net', 'client.example.org'})
        with self.assertRaises(ValueError):
            sync.project('Cryptocurrency', sync.SOURCES['Cryptocurrency'], b'regex:.*', [])

    def test_reject_invalid(self):
        previous = (sync.ARCHIVE / 'TestFlight.list').read_bytes()
        for data in [b'', b'<html>429</html>', previous + b'\n[Proxy]\n',
                     previous.replace(b'testflight.apple.com', b'com'),
                     previous.replace(b'DOMAIN-KEYWORD,testflight', b'FINAL,DIRECT')]:
            with self.assertRaises(ValueError):
                sync.validate('TestFlight', data, previous)

    def test_host_backoff(self):
        sources = {n: {**sync.SOURCES[n], 'url': f'https://example.org/{n}.list'}
                   for n in ('LinkedIn', 'Threads')}
        sources['Speedtest'] = {**sync.SOURCES['Speedtest'], 'url': 'https://example.net/Speedtest.list'}
        files = {n: (sync.ARCHIVE / (n + '.list')).read_bytes() for n in sources}
        before = files.copy()
        for code in (403, 429):
            error = HTTPError('https://example.org', code, 'unavailable', {}, None)
            with self.subTest(code=code), patch.object(sync, 'SOURCES', sources), \
                    patch.object(sync.time, 'sleep'), patch('builtins.print'), \
                    patch.object(sync, 'fetch', side_effect=[error, files['Speedtest']]) as fetch:
                self.assertEqual(sync.refresh(files, sources), ['LinkedIn', 'Threads'])
                self.assertEqual(fetch.call_count, 2)
                self.assertEqual(files, before)

    def test_retry_after(self):
        url = sync.SOURCES['Wise']['url']
        short = HTTPError(url, 429, 'wait', {'Retry-After': '5'}, None)
        long = HTTPError(url, 429, 'wait', {'Retry-After': '180'}, None)
        with patch.object(sync.time, 'sleep') as sleep, \
                patch.object(sync, 'fetch', side_effect=[short, b'ok', long]) as fetch:
            self.assertEqual(sync.download(url), b'ok')
            with self.assertRaises(HTTPError):
                sync.download(url)
            sleep.assert_called_once_with(5)
            self.assertEqual(fetch.call_count, 3)

    def test_repo_failure_does_not_block_other_repositories(self):
        sources = {n: sync.SOURCES[n] for n in ('Wise', 'N26', 'Speedtest')}
        files = {n: (sync.ARCHIVE / (n + '.list')).read_bytes() for n in sources}
        error = HTTPError(sources['Wise']['url'], 403, 'forbidden', {}, None)
        with patch('builtins.print'), patch.object(sync, 'fetch', side_effect=[error, files['Speedtest']]) as fetch:
            self.assertEqual(sync.refresh(files, sources), ['Wise', 'N26'])
            self.assertEqual(fetch.call_count, 2)

    def test_split_once(self):
        domain, other = 'Tencent_domain-set', 'Tencent_rule-set'
        sources = {n: dict(sync.SOURCES[n]) for n in (domain, other)}
        for spec in sources.values():
            spec.pop('overrides')
        files = {domain: b'# NAME: Tencent\n.example.org\n',
                 other: b'# NAME: Tencent\nIP-CIDR,192.0.2.0/24,no-resolve\n'}
        raw = b'# NAME: Tencent\n# TOTAL: 2\nDOMAIN-SUFFIX,example.org\nIP-CIDR,192.0.2.0/24,no-resolve\n'
        before = files.copy()
        with patch('builtins.print'), patch.object(sync, 'fetch', return_value=raw) as fetch:
            self.assertEqual(sync.refresh(files, sources), [])
            fetch.assert_called_once_with(sources[domain]['url'])
        with patch('builtins.print'), patch.object(sync, 'fetch', return_value=raw.replace(b'TOTAL: 2', b'TOTAL: 3')):
            self.assertEqual(sync.refresh(files, sources), [domain, other])
        self.assertEqual(files, before)

    def test_migration_delta(self):
        name = 'Binance'
        source = {name: sync.SOURCES[name]}
        original = (sync.ARCHIVE / 'Binance.list').read_bytes()
        files = {name: original}
        local = {'DOMAIN-SUFFIX,' + s for s in ('appsflayer.com', 'bnappzh.co', 'bnbzh.ac')}
        base = set(sync.entries(original)) - local
        base.add('DOMAIN-SUFFIX,binancefuture.com')
        raw = '\n'.join(r.replace('DOMAIN-SUFFIX,', '+.').replace('DOMAIN,', '') for r in sorted(base)).encode()
        changed = raw.replace(b'+.binance.cc\n', b'+.new.example.org\n')
        with patch('builtins.print'), patch.object(sync, 'fetch', side_effect=[raw, changed, changed, raw]):
            self.assertEqual(sync.refresh(files, source), [])
            self.assertEqual(files[name], original)
            self.assertEqual(sync.refresh(files, source), [])
            updated = files[name]
            expected = set(sync.entries(original)) - {'DOMAIN-SUFFIX,binance.cc'} | {'DOMAIN-SUFFIX,new.example.org'}
            self.assertEqual(set(sync.entries(updated)), expected)
            self.assertEqual(sync.refresh(files, source), [])
            self.assertEqual(files[name], updated)
            self.assertEqual(sync.refresh(files, source), [])
            self.assertEqual(set(sync.entries(files[name])), set(sync.entries(original)))

    def test_small_list_and_untrusted_changes(self):
        name = 'Wise'
        files = {name: (sync.ARCHIVE / 'Wise.list').read_bytes()}
        source = {name: sync.SOURCES[name]}
        raw = b'+.wise.com\n+.transferwise.com\n+.wise.example\n'
        with patch('builtins.print'), patch.object(sync, 'fetch', side_effect=[raw, raw + b'+.net\n', b'+.one.example\n']):
            self.assertEqual(sync.refresh(files, source), [])
            self.assertIn(b'DOMAIN-SUFFIX,wise.example', files[name])
            before = files.copy()
            self.assertEqual(sync.refresh(files, source), [name])
            self.assertEqual(sync.refresh(files, source), [name])
            self.assertEqual(files, before)

    def test_other_formats(self):
        samples = [
            ('ChinaASN', b'4134\n', {'IP-ASN,4134,no-resolve'}),
            ('China_rule-set', b'192.0.2.0/24\n2001:db8::/32\n', {'IP-CIDR,192.0.2.0/24,no-resolve'}),
            ('AppleCDN', b'server=/swcdn.apple.com/114.114.114.114\n', {'DOMAIN,swcdn.apple.com'}),
        ]
        for name, raw, expected in samples:
            with self.subTest(name=name):
                spec = sync.SOURCES[name]
                self.assertEqual(sync.project(name, spec, raw, []), expected)
                with self.assertRaises(ValueError):
                    sync.project(name, spec, raw + b'FINAL,DIRECT\n', [])

    def test_overrides_bound_to_upstream(self):
        for name, spec in sync.SOURCES.items():
            with self.subTest(name=name):
                self.assertNotIn('.pages.dev/', spec['url'])
                if 'overrides' not in spec:
                    continue
                path = sync.CUSTOM / spec['overrides']
                sync.apply_overrides(set(), path, spec['url'])
                with self.assertRaises(ValueError):
                    sync.apply_overrides(set(), path, 'https://example.org/different')

    def test_automatic_updates(self):
        names = ('AdobeActivation', 'Emby', 'Instagram', 'Twitter', 'Facebook',
                 'Discord', 'Reddit', 'LinkedIn', 'Threads', 'Snap')
        for name in names:
            with self.subTest(name=name), patch('builtins.print'):
                spec = sync.SOURCES[name]
                original = (sync.ARCHIVE / (name + '.list')).read_bytes()
                files = {name: original}
                rules = set(sync.entries(original))
                upstream = rules.copy()
                if 'overrides' in spec:
                    for change in sync.entries((sync.CUSTOM / spec['overrides']).read_bytes()):
                        if change.startswith('+'):
                            upstream.remove(change[1:])
                        else:
                            upstream.add(change[1:])
                addition = ('DOMAIN,new.adobe.com' if name == 'AdobeActivation'
                            else 'DOMAIN-SUFFIX,service.example')
                base = self.upstream_data(name, spec, upstream)
                changed = self.upstream_data(name, spec, upstream | {addition})
                with patch.object(sync, 'fetch', side_effect=[base, changed, changed, base]) as fetch:
                    self.assertEqual(sync.refresh(files, {name: spec}), [])
                    self.assertEqual(files[name], original)
                    self.assertEqual(sync.refresh(files, {name: spec}), [])
                    self.assertEqual(set(sync.entries(files[name])), rules | {addition})
                    updated = files[name]
                    self.assertEqual(sync.refresh(files, {name: spec}), [])
                    self.assertEqual(files[name], updated)
                    self.assertEqual(sync.refresh(files, {name: spec}), [])
                    self.assertEqual(sync.entries(files[name]), sync.entries(original))
                    self.assertEqual(fetch.call_count, 4)

    @staticmethod
    def upstream_data(name, spec, rules):
        if spec['format'] == 'geo':
            return '\n'.join(r.replace('DOMAIN-SUFFIX,', '+.') for r in sorted(rules)).encode()
        return sync.render(name, spec['url'], sorted(rules), None)

    def test_restricted_upstreams(self):
        for name in ('AdobeActivation', 'Facebook', 'Twitter', 'Instagram', 'Emby'):
            with self.subTest(name=name):
                spec = sync.SOURCES[name]
                original = sync.entries((sync.ARCHIVE / (name + '.list')).read_bytes())
                valid = 'DOMAIN,new.adobe.io' if name == 'AdobeActivation' else 'DOMAIN-SUFFIX,service.example'
                incoming = {valid, 'IP-CIDR,192.0.2.0/24,no-resolve', 'IP-ASN,64500,no-resolve',
                            'DOMAIN-KEYWORD,unexpected', 'USER-AGENT,Any*'}
                if name == 'AdobeActivation':
                    incoming.update({'DOMAIN,shared.notadobe.com', 'DOMAIN,example.net', 'DOMAIN-SUFFIX,adobe.io'})
                data = self.upstream_data(name, spec, incoming)
                self.assertEqual(sync.project(name, spec, data, original), {valid})

    def test_threads_routing(self):
        files = sync.load()
        spec = sync.SOURCES['Threads']
        with patch.object(sync, 'fetch', return_value=b'+.threads.com\n+.threads.example\n'), patch('builtins.print'):
            self.assertEqual(sync.refresh(files, {'Threads': spec}), [])
        with self.assertRaisesRegex(ValueError, 'www.threads.net'):
            sync.verify(files)
        previous = files.copy()
        for bad in (b'<html>', b'+.threads.com\n'):
            with patch.object(sync, 'fetch', return_value=bad), patch('builtins.print'):
                self.assertEqual(sync.refresh(files, {'Threads': spec}), ['Threads'])
                self.assertEqual(files, previous)

    def test_routes(self):
        files = sync.load()
        files['ForeignAI'] += b'\nDOMAIN-SUFFIX,sentry.io\n'
        with self.assertRaisesRegex(ValueError, 'route changed'):
            sync.verify(files)

    def test_duplicate_publication_path(self):
        files = sync.load()
        with patch.dict(sync.SOURCES['TestFlight'], path=sync.SOURCES['Apple']['path']):
            with self.assertRaisesRegex(ValueError, 'duplicate publication path'):
                sync.verify(files)

    def test_testflight_precedes_apple(self):
        files = sync.load()
        files['TestFlight'] = b'# NAME: TestFlight\nDOMAIN,testflight.apple.com\n'
        with self.assertRaisesRegex(ValueError, 'route changed for beta-testflight'):
            sync.verify(files)

    def test_resolver_subnet(self):
        files = sync.load()
        files['Netflix_rule-set'] += b'\nIP-CIDR,34.226.106.0/24,no-resolve\n'
        with self.assertRaisesRegex(ValueError, 'route changed for 34.226.106.180'):
            sync.verify(files)

    def test_shared_aws(self):
        for name, count in (('Netflix_domain-set', 1), ('Disney', 1), ('HBO', 3), ('GlobalMedia_domain-set', 7)):
            with self.subTest(name=name):
                original = (sync.ARCHIVE / (name + '.list')).read_bytes()
                filtered = sync.entries(sync.filter_shared_rules(name, original))
                self.assertEqual(len(sync.entries(original)) - len(filtered), count)
                self.assertFalse(any(rule.split(',')[-1].lstrip('.') in sync.SHARED_AWS for rule in filtered))
                if name in ('HBO', 'GlobalMedia_domain-set'):
                    self.assertTrue(any('44wilhpljf.execute-api.ap-southeast-1.amazonaws.com' in rule for rule in filtered))

    def test_whatsapp_addresses(self):
        previous = (sync.ARCHIVE / 'Whatsapp.list').read_bytes()
        filtered = sync.entries(sync.filter_shared_rules('Whatsapp', previous))
        self.assertEqual(filtered, [rule for rule in sync.entries(previous) if not rule.startswith('IP-CIDR,')])
        sources = {**sync.load(), 'Whatsapp': previous}
        with self.assertRaisesRegex(ValueError, 'unfiltered shared rules'):
            sync.verify(sources)

    def test_netflix_resolver_address(self):
        name = 'Netflix_rule-set'
        previous = (sync.ARCHIVE / (name + '.list')).read_bytes()
        rule = 'IP-CIDR,34.226.106.180/32,no-resolve'
        expected = sync.entries(previous)
        expected.remove(rule)
        filtered = sync.filter_shared_rules(name, previous)
        self.assertEqual(sync.entries(filtered), expected)
        self.assertEqual(sync.filter_shared_rules(name, filtered), filtered)
        with self.assertRaisesRegex(ValueError, 'unfiltered shared rules'):
            sync.verify({**sync.load(), name: previous})

    def test_finance(self):
        files = {n: (sync.ARCHIVE / (n + '.list')).read_bytes() for n in ('Binance', 'Cryptocurrency')}
        merged = sync.entries(sync.crypto_union(files))
        self.assertEqual(len(merged), 250)
        self.assertEqual(set(merged), set(sync.entries(files['Binance'])) | set(sync.entries(files['Cryptocurrency'])))


if __name__ == '__main__':
    unittest.main()
