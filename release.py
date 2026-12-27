"""Package the Mac helper and browser builds, optionally with a signed Firefox XPI."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--signed-firefox', type=Path, help='Mozilla-signed XPI already tested in Firefox')
args = parser.parse_args()
out = root / 'dist'
out.mkdir(exist_ok=True)
package = root / 'package'
files = ['Install Helper.command','Remove Helper.command','setup.py','yt-trim-host']
assets = ['manifest.json','background.js','content.js','icon16.png','icon32.png','icon128.png','popup.html','popup.css','popup.js']
firefox = package / 'Firefox'
manifest = json.loads((firefox / 'manifest.json').read_text())
version = manifest['version']
if args.signed_firefox:
    # Check contents against the current sources. Firefox verifies the signature
    # itself during the permanent installation test before release.
    with zipfile.ZipFile(args.signed_firefox) as signed:
        names = signed.namelist()
        if len(set(names)) != len(names) or signed.testzip() is not None:
            parser.error('Invalid XPI archive')
        metadata = {name for name in names if name.startswith('META-INF/')}
        if not {'META-INF/mozilla.rsa','META-INF/mozilla.sf','META-INF/manifest.mf'} <= metadata:
            parser.error('Missing Mozilla signature files')
        if set(names) - metadata != set(assets):
            parser.error('Unexpected Firefox file list')
        for name in assets:
            contents = signed.read(name)
            expected = (firefox / name).read_bytes()
            # Mozilla may remove the manifest's final line break when signing.
            if name == 'manifest.json' and contents + b'\n' == expected:
                continue
            if contents != expected:
                parser.error('Different Firefox file in XPI: ' + name)

    gecko = manifest['browser_specific_settings']['gecko']
    if gecko.get('update_url') != 'https://raw.githubusercontent.com/bchkv/yt-trim-plugin/main/updates.json':
        parser.error('Unexpected Firefox update URL')
    update = {
        'version': version,
        'update_link': f'https://github.com/bchkv/yt-trim-plugin/releases/download/v{version}/YT-Trim-Firefox.xpi',
        'update_hash': 'sha256:' + hashlib.sha256(args.signed_firefox.read_bytes()).hexdigest(),
        'applications': {'gecko': {'strict_min_version': gecko['strict_min_version']}},
    }
    # Stage the feed. Publish only after the versioned URL serves this exact XPI.
    feed = {'addons': {gecko['id']: {'updates': [update]}}}
    (out / 'updates.json').write_text(json.dumps(feed, indent=2) + '\n')
    print(out / 'updates.json')

for browser in (['Chrome'] if args.signed_firefox else ['Chrome','Firefox']):
    for name in assets:
        files.append(browser + '/' + name)
target = out / 'YT-Trim-macOS-arm64.zip'
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for name in files:
        z.write(package/name, 'YT Trim/' + name)
    if args.signed_firefox:
        z.write(args.signed_firefox, 'YT Trim/YT-Trim-Firefox.xpi')
    z.write(root/'README.md','YT Trim/README.md')
print(target)

# Mozilla needs just the extension with manifest.json at the archive root.
submission = out / f'YT-Trim-Firefox-{version}-submission.zip'
with zipfile.ZipFile(submission, 'w') as archive:
    for name in assets:
        entry = zipfile.ZipInfo(name)
        entry.create_system = 3
        entry.external_attr = 0o100644 << 16
        archive.writestr(entry, (firefox / name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
print(submission)
