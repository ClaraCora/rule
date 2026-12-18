import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import sync_custom as sync


class SyncTests(unittest.TestCase):
    def test_geo(self):
        data = b'client.example.org\n+.example.net\n'
        self.assertEqual(sync.entries(sync.convert_geo('Cryptocurrency', data)),
                         ['DOMAIN,client.example.org', 'DOMAIN-SUFFIX,example.net'])
        self.assertEqual(sync.entries(sync.convert_geo('Cloudflare_domain-set', data)),
                         ['.example.net', 'client.example.org'])
        with self.assertRaises(ValueError):
            sync.convert_geo('Cryptocurrency', b'regex:.*')

    def test_reject_invalid(self):
        previous = (sync.ARCHIVE / 'TestFlight.list').read_bytes()
        for data in [b'', b'<html>429</html>', previous + b'\n[Proxy]\n',
                     previous.replace(b'testflight.apple.com', b'com'),
                     previous.replace(b'DOMAIN-KEYWORD,testflight', b'FINAL,DIRECT')]:
            with self.assertRaises(ValueError):
                sync.validate('TestFlight', data, previous)

    def test_429(self):
        sources = {n: sync.SOURCES[n] for n in ('LinkedIn', 'Threads', 'Speedtest')}
        files = {n: (sync.ARCHIVE / (n + '.list')).read_bytes() for n in sources}
        before = files.copy()
        responses = [HTTPError('https://example.org', 429, 'limit', {}, None), files['Speedtest']]
        with patch.object(sync, 'SOURCES', sources), patch.object(sync.time, 'sleep'), \
                patch.object(sync, 'fetch', side_effect=responses) as fetch, patch('builtins.print'):
            self.assertEqual(sync.refresh(files), ['LinkedIn', 'Threads'])
            self.assertEqual(fetch.call_count, 2)
            self.assertEqual(files, before)

    def test_routes(self):
        files = sync.load()
        files['ForeignAI'] += b'\nDOMAIN-SUFFIX,sentry.io\n'
        with self.assertRaisesRegex(ValueError, 'route changed'):
            sync.verify(files)

    def test_finance(self):
        files = {n: (sync.ARCHIVE / (n + '.list')).read_bytes() for n in ('Binance', 'Cryptocurrency')}
        merged = sync.entries(sync.crypto_union(files))
        self.assertEqual(len(merged), 250)
        self.assertEqual(set(merged), set(sync.entries(files['Binance'])) | set(sync.entries(files['Cryptocurrency'])))


if __name__ == '__main__':
    unittest.main()
