"""Package an explicit list of runtime files, including the executable bits."""
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parent
out = root / 'dist'
out.mkdir(exist_ok=True)
package = root / 'package'
files = ['Install Helper.command','Remove Helper.command','setup.py','yt-trim-host']
for browser in ['Chrome','Firefox']:
    for name in ['manifest.json','background.js','content.js','icon16.png','icon32.png','icon128.png','popup.html','popup.css','popup.js']:
        files.append(browser + '/' + name)
target = out / 'YT-Trim-macOS-arm64.zip'
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for name in files:
        z.write(package/name, 'YT Trim/' + name)
    z.write(root/'README.md','YT Trim/README.md')
print(target)
