"""Install or remove the per-user native host. No browser settings, cookies or bookmarks are touched."""
import os,sys,stat,subprocess,json,shutil,tempfile
from pathlib import Path
BASE=Path(__file__).resolve().parent
HOST='local.yt_trim.export'
CHROME='lbjhjkpdlnckbclamdkahkgdfadcfmcm'
FIREFOX='yt-trim@extensions.local'
def configure(home,remove=False):
    support=home/'Library/Application Support'
    folder=support/'YT Trim Extension'
    exe=folder/'yt-trim-host'
    marker=folder/'installed-by-yt-trim'
    configs = {support/'Google/Chrome/NativeMessagingHosts':{'allowed_origins':['chrome-extension://'+CHROME+'/']},
               support/'Mozilla/NativeMessagingHosts':{'allowed_extensions':[FIREFOX]}}
    manifests={}
    for path,fields in configs.items():
        dest=path/(HOST+'.json')
        info=dict(name=HOST,description='YT Trim MP4 export',path=str(exe),type='stdio',**fields)
        if dest.is_symlink() or (dest.exists() and json.loads(dest.read_text())!=info):
            raise SystemExit('A different registration already exists at '+str(dest)+'. Nothing changed.')
        manifests[dest]=info
    if folder.is_symlink() or exe.is_symlink() or marker.is_symlink() or (exe.exists() and not marker.exists()):
        raise SystemExit('The helper folder is already in use. Nothing changed.')
    if remove:
        for dest in manifests:
            if dest.exists():dest.unlink()
        if marker.is_file() and marker.read_text()==HOST:
            if exe.is_file():exe.unlink()
            marker.unlink()
            if not any(folder.iterdir()):folder.rmdir()
        print('Removed the YT Trim helper. Remove YT Trim in the browser too. Your clips were kept.')
        return
    binary=BASE/'yt-trim-host'
    subprocess.run(['/usr/bin/codesign','--verify','--strict',str(binary)],check=True)
    def write(path,content,binary=False):
        path.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as t:
            t.write(content)
        os.chmod(t.name,0o700 if binary else 0o600)
        os.replace(t.name,path)
    write(marker,HOST.encode())
    write(exe,binary.read_bytes(),True)
    for dest,info in manifests.items():
        write(dest,(json.dumps(info,indent=2)+'\n').encode())
    print('YT Trim helper installed for this Mac user. No login item or running service was added.')
    print('Chrome: open chrome://extensions, turn on Developer mode, click Load unpacked and select the Chrome folder.')
    if (BASE/'YT-Trim-Firefox.xpi').is_file():
        print('Firefox: open about:addons, click the gear, select Install Add-on From File and choose YT-Trim-Firefox.xpi.')
    else:
        print('Firefox: open about:debugging#/runtime/this-firefox, select Load Temporary Add-on and choose Firefox/manifest.json.')
    print('Reload your YouTube tab and press Option-S at both ends of a clip.')
if __name__=='__main__':
    if len(sys.argv)!=2 or sys.argv[1] not in ('install','remove'): raise SystemExit('Use the Install Helper or Remove Helper command.')
    configure(Path.home(),sys.argv[1]=='remove')
