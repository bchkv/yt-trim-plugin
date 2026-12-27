from pathlib import Path
import shutil,json
root=Path(__file__).resolve().parent
ids=json.loads((root/'ids.json').read_text())
hosts=['https://www.youtube.com/*','https://youtube.com/*','https://m.youtube.com/*']
icons={str(size):f'icon{size}.png' for size in [16,32,128]}
for browser in ['Chrome','Firefox']:
 dest=root/'package'/browser
 shutil.copytree(root/'common',dest,dirs_exist_ok=True)
 cfg=dict(manifest_version=3,name='YT Trim',version='3.0.0',description='Mark a YouTube range with Option-S and copy a local MP4 using the YT Trim Mac helper.',icons=icons,
          permissions=['nativeMessaging','storage'],host_permissions=hosts,content_scripts=[dict(matches=hosts,js=['content.js'],run_at='document_start')],action=dict(default_title='YT Trim',default_popup='popup.html',default_icon=icons))
 if browser=='Chrome':
  cfg.update(background=dict(service_worker='background.js'),key=ids['key'],minimum_chrome_version='116')
 else:
  # Native messaging hands a YouTube video identifier and selected playback
  # range to yt-dlp via the local Mac helper. Firefox handles install consent.
  gecko=dict(id=ids['firefox'],strict_min_version='140.0',
             update_url='https://raw.githubusercontent.com/bchkv/yt-trim-plugin/main/updates.json',
             data_collection_permissions=dict(required=['browsingActivity','websiteContent','websiteActivity']))
  cfg.update(version='3.0.2',background=dict(scripts=['background.js']),browser_specific_settings=dict(gecko=gecko))
 (dest/'manifest.json').write_text(json.dumps(cfg,indent=2)+'\n')
