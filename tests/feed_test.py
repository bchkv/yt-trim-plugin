"""Verify the public or staged Firefox feed, including the versioned download."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import zipfile

root = Path(__file__).resolve().parents[1]
repo = 'bchkv/yt-trim-plugin'
feed_url = f'https://raw.githubusercontent.com/{repo}/main/updates.json'
addon = json.loads((root / 'ids.json').read_text())['firefox']
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--live', action='store_true', help='Fetch the feed and XPI over HTTPS')
parser.add_argument('--staged', action='store_true', help='Check dist/updates.json against the published XPI before promoting it')
parser.add_argument('--xpi', type=Path, help='Check an already downloaded XPI offline')
args = parser.parse_args()
if args.live and (args.staged or args.xpi):
    parser.error('--live checks the public feed and public XPI together')


def download(url):
    return subprocess.check_output([
        'curl', '--fail', '--location', '--silent', '--show-error', '--max-time', '60',
        '--proto', '=https', '--proto-redir', '=https', url,
    ])


feed = json.loads((root / ('dist' if args.staged else '') / 'updates.json').read_text())
if args.live:
    assert json.loads(download(feed_url)) == feed, 'Public feed differs from updates.json'
assert set(feed['addons']) == {addon}
entry, = feed['addons'][addon]['updates']
version = entry['version']
assert re.fullmatch(r'[0-9]+(?:\.[0-9]+){2}', version)
assert entry['update_link'] == f'https://github.com/{repo}/releases/download/v{version}/YT-Trim-Firefox.xpi'
assert re.fullmatch(r'sha256:[a-f0-9]{64}', entry['update_hash'])
if args.staged:
    assert version == json.loads((root / 'package/Firefox/manifest.json').read_text())['version']
if args.xpi or args.live or args.staged:
    data = args.xpi.read_bytes() if args.xpi else download(entry['update_link'])
    assert 'sha256:' + hashlib.sha256(data).hexdigest() == entry['update_hash']
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.testzip() is None
        assert {'META-INF/mozilla.rsa', 'META-INF/mozilla.sf', 'META-INF/manifest.mf'} <= set(archive.namelist())
        manifest = json.loads(archive.read('manifest.json'))
    gecko = manifest['browser_specific_settings']['gecko']
    assert manifest['version'] == version and gecko['id'] == addon
    assert gecko['strict_min_version'] == entry['applications']['gecko']['strict_min_version']
    # The first signed release predates the built-in update feed.
    if version != '3.0.1':
        assert gecko.get('update_url') == feed_url
    print('PASS XPI ID, version, compatibility, signature file presence and SHA-256')
print('PASS Firefox update feed for', addon, version)
