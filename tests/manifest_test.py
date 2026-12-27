"""Check browser/host identity, scope, and matching artifacts. No network required."""
import base64
import hashlib
import json
from pathlib import Path
import runpy

root = Path(__file__).resolve().parents[1]
setup = runpy.run_path(str(root / 'package/setup.py'))
expected = json.loads((root / 'ids.json').read_text())
for browser in ('Chrome', 'Firefox'):
    ext = root / 'package' / browser
    data = json.loads((ext / 'manifest.json').read_text())
    assert data['manifest_version'] == 3
    assert set(data['permissions']) == {'nativeMessaging', 'storage'}
    assert set(data['host_permissions']) == {'https://www.youtube.com/*', 'https://m.youtube.com/*', 'https://youtube.com/*'}
    assert data['content_scripts'][0]['matches'] == data['host_permissions']
    assert data['action']['default_popup'] == 'popup.html'
    for asset in (root / 'common').iterdir():
        if not asset.name.startswith('.'):
            assert (ext / asset.name).read_bytes() == asset.read_bytes()
    if browser == 'Chrome':
        assert 'update_url' not in data and 'browser_specific_settings' not in data
        digest = hashlib.sha256(base64.b64decode(data['key'])).hexdigest()[:32]
        extension_id = ''.join(chr(ord('a')+int(c,16)) for c in digest)
        assert extension_id == expected['chrome'] == setup['CHROME']
    else:
        settings = data['browser_specific_settings']
        assert set(settings) == {'gecko'}  # macOS host, no Android build
        gecko = settings['gecko']
        assert gecko['id'] == expected['firefox'] == setup['FIREFOX']
        assert gecko['update_url'] == 'https://raw.githubusercontent.com/bchkv/yt-trim-plugin/main/updates.json'
        assert int(gecko['strict_min_version'].split('.')[0]) >= 140
        assert set(gecko['data_collection_permissions']['required']) == {
            'browsingActivity', 'websiteContent', 'websiteActivity'
        }
assert setup['HOST'] == expected['host']
assert expected['host'] in (root/'common/background.js').read_text()
print('PASS browser identity and scope checks')
