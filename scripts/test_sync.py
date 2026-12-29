import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import sync_custom as sync


class SyncTests(unittest.TestCase):
    def test_geo(self):
        data = b'client.example.org\n+.example.net\n'
        url = 'https://example.org/geo.txt'
        self.assertEqual(sync.entries(sync.convert_geo('Cryptocurrency', data, url)),
                         ['DOMAIN,client.example.org', 'DOMAIN-SUFFIX,example.net'])
        self.assertEqual(sync.entries(sync.convert_geo('Cloudflare_domain-set', data, url)),
                         ['.example.net', 'client.example.org'])
        with self.assertRaises(ValueError):
            sync.convert_geo('Cryptocurrency', b'regex:.*', url)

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

    def test_preserve_replacement(self):
        name = 'Threads'
        source = {name: sync.SOURCES[name]}
        published = (sync.ARCHIVE / (name + '.list')).read_bytes()
        files = {name: published}
        with patch.object(sync, 'fetch', return_value=b'+.threads.com\n+.threads.example\n'), \
                patch('builtins.print') as print_status:
            self.assertEqual(sync.refresh(files, source), [])
            self.assertEqual(files[name], published)
            self.assertIn('upstream +1/-1', print_status.call_args.args[0])
        with patch.object(sync, 'fetch', return_value=b'<html>'), patch('builtins.print'):
            self.assertEqual(sync.refresh(files, source), [name])
            self.assertEqual(files[name], published)

    def test_routes(self):
        files = sync.load()
        files['ForeignAI'] += b'\nDOMAIN-SUFFIX,sentry.io\n'
        with self.assertRaisesRegex(ValueError, 'route changed'):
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
