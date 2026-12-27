"""Package an explicit list of runtime files, including the executable bits."""
import json
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parent
out = root / 'dist'
out.mkdir(exist_ok=True)
package = root / 'package'
files = ['Install Helper.command','Remove Helper.command','setup.py','yt-trim-host']
assets = ['manifest.json','background.js','content.js','icon16.png','icon32.png','icon128.png','popup.html','popup.css','popup.js']
for browser in ['Chrome','Firefox']:
    for name in assets:
        files.append(browser + '/' + name)
target = out / 'YT-Trim-macOS-arm64.zip'
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for name in files:
        z.write(package/name, 'YT Trim/' + name)
    z.write(root/'README.md','YT Trim/README.md')
print(target)

# Mozilla needs just the extension with manifest.json at the archive root.
firefox = package / 'Firefox'
version = json.loads((firefox / 'manifest.json').read_text())['version']
submission = out / f'YT-Trim-Firefox-{version}-submission.zip'
with zipfile.ZipFile(submission, 'w') as archive:
    for name in assets:
        entry = zipfile.ZipInfo(name)
        entry.create_system = 3
        entry.external_attr = 0o100644 << 16
        archive.writestr(entry, (firefox / name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
print(submission)
