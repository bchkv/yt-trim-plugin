# YT Trim

Press **⌥S** on YouTube, jump to the end of a technique, and press **⌥S** again. When the clip is ready, press **⌘V** in Obsidian to embed the video in a note. You can paste into Finder or another app that accepts files, too.

YT Trim uses the player’s timestamps. Pauses, playback speed, the mouse pointer and on-screen controls do not appear in the export. You can skip straight to the end of a clip.

[Download YT Trim for Apple silicon Macs](https://github.com/bchkv/yt-trim-plugin/releases/latest/download/YT-Trim-macOS-arm64.zip) · [Firefox extension only](https://github.com/bchkv/yt-trim-plugin/releases/latest/download/YT-Trim-Firefox.xpi)

## Requirements

- Apple silicon Mac running macOS 15.2 or newer.
- Google Chrome 116+ or desktop Firefox 140+.
- [yt-dlp](https://github.com/yt-dlp/yt-dlp), [FFmpeg](https://ffmpeg.org/) with libx264, and a [supported JavaScript runtime and EJS](https://github.com/yt-dlp/yt-dlp/wiki/EJS) for YouTube extraction. The helper looks in `~/.local/bin`, `/opt/homebrew/bin`, `/usr/local/bin`, `/usr/bin` and `/bin`.
- Apple Command Line Tools for the Python 3 installer. Building from source also requires a Swift toolchain and a macOS SDK supporting macOS 15.2.

## Install

1. Unzip the release and keep the **YT Trim** folder in a permanent location. The helper is locally signed and has not been notarized by Apple. Review the source and build locally if preferred.
2. Run **Install Helper.command** once. It registers a helper for your macOS user. The browser starts it on demand. No background service or login item is added.
3. Follow the steps below for your browser, then reload any YouTube tabs you already had open.

### Chrome

Open `chrome://extensions`, enable **Developer mode**, click **Load unpacked** and select the **Chrome** folder. Keep the unpacked folder in place. [Chrome’s local installation guide](https://developer.chrome.com/docs/extensions/get-started/tutorial/hello-world#load-unpacked)

### Firefox

1. If you previously loaded YT Trim as a temporary extension, restart Firefox once to clear that copy.
2. Open `about:addons` (⌘⇧A), click the gear menu, choose **Install Add-on From File…** and select **YT-Trim-Firefox.xpi** in the extracted folder.
3. Review the Firefox permissions, add the extension and allow YT Trim to run on YouTube. Reload any existing YouTube tabs.

The Mozilla-signed extension stays installed after a restart. **3.0.1 requires a manual upgrade.** Once a newer signed version is available, install its XPI over the existing extension using the steps above. You can keep the 3.0.0 Mac helper.

The Firefox build starting with 3.0.2 uses [Firefox’s built-in updater](https://extensionworkshop.com/documentation/manage/updating-your-extension/). With automatic updates enabled in Firefox, the browser checks a [fixed GitHub URL](https://raw.githubusercontent.com/bchkv/yt-trim-plugin/main/updates.json) for signed releases. The URL contains no personal or video information. These updates cover the Firefox extension only. Chrome and the Mac helper are installed separately.

For development only, open `about:debugging#/runtime/this-firefox`, click **Load Temporary Add-on**, and choose **package/Firefox/manifest.json** after building from source. [Firefox removes temporary add-ons when the browser restarts](https://extensionworkshop.com/documentation/develop/temporary-installation-in-firefox/).

## Use

| Action | Result |
| --- | --- |
| ⌥S | Mark the current playback time. |
| ⌥S again | Export from the start mark to the new time, then copy the file. |
| Esc | Clear a pending start mark. |
| Toolbar button | Enter or adjust both times, reset a range, or copy the last clip again. |
| ⌘V in a note | Paste the copied file into your vault. |

Only use videos you have permission to download. The shortcut ignores text fields, active ads and unfinished seeks. For manual times, enter seconds, `MM:SS` or `HH:MM:SS`. The end is an absolute position. For example, 03:21 to 04:40 selects 79 seconds.

Clips stay in **~/Movies/YouTube Clips**. Each file includes the YouTube ID, both timestamps and a unique suffix. Pasting in Obsidian normally creates a second copy in your vault. Keep the original in place until you paste.

The helper asks yt-dlp for a time range and uses FFmpeg to produce H.264 video up to 720 pixels high with AAC audio. It checks both tracks and duration before copying a macOS file reference. Frame rounding can introduce a small timing difference. Transfer size and processing time depend on the stream, server seeking and your connection. Active live streams and videos without audio are unsupported.

## Access and privacy

The extension runs on YouTube pages only. It passes a video ID and two timestamps to a local helper using [browser native messaging](https://developer.mozilla.org/en-US/docs/Mozilla/Add-ons/WebExtensions/Native_messaging). The helper contacts YouTube via yt-dlp. The extension stores the last filename and export status in browser session storage. It doesn’t read your clipboard or request browser cookie permissions.

YT Trim 3.0.1 for Firefox declares browsing activity, website content and website activity for the video identifier, clip selection and requested download. The helper receives these details only when you request an export. Copying an existing clip again sends its filename to the helper. There is no analytics service.

Regular exports explicitly disable browser cookies. **Use sign-in once** in the toolbar asks for a separate macOS confirmation. If you allow it, the local yt-dlp program can access cookies across the browser’s default or most recent profile, including sites outside YouTube. Use this only when authorized and necessary. The [yt-dlp project warns about account restrictions](https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies). Sign-in does not guarantee a successful export. If the video player shows an access notice, resolve that first.

## Troubleshooting

- **Setup needed** — run the installer, check that yt-dlp and FFmpeg are installed, then reopen the popup.
- **No response to ⌥S** — reload the tab, check extension site access, and move focus out of any text field. Use the toolbar to set times manually if another app owns the shortcut.
- **YouTube declines an export** — check video access and your yt-dlp version. For your own uploads, [YouTube Studio](https://support.google.com/youtube/answer/56100) also offers file downloads.
- **Paste failed** — use **Copy last MP4** in the toolbar or drag the file from the clips folder.

## Build and remove

Run `./build.sh` from the repository root. This compiles and ad hoc signs the native helper, assembles both Manifest V3 extensions, checks the manifests and installer using a temporary directory, and writes the distributable archive to `dist/`. The Chrome manifest’s public key keeps its unpacked ID stable. No private signing key is included.

The build also creates a Firefox-only `*-submission.zip` in `dist/` for [Mozilla signing](https://extensionworkshop.com/documentation/publish/submitting-an-add-on/). This unsigned archive contains the generated manifest and the original scripts, styles, HTML and icons from `common/`. It excludes the Mac helper and the Chrome build.

For a signed release, test the returned XPI in a fresh Firefox profile and confirm it remains enabled after restarting. Then run `python3 -I release.py --signed-firefox /path/to/signed.xpi` from the repository root. The packager compares the extension files with the local build and includes the original XPI in the Mac ZIP. Firefox verifies the Mozilla signature during installation.

### Publishing a Firefox update

1. The signed release command also generates `dist/updates.json` with the extension ID, minimum Firefox version, versioned HTTPS download URL and SHA-256 of the signed XPI.
2. Publish the tested file as `YT-Trim-Firefox.xpi` alongside the Mac ZIP on the GitHub release tagged `v<version>`. Keep the old release available.
3. Run `python3 -I tests/feed_test.py --staged`. It checks the public download against the staged feed. If it passes, copy `dist/updates.json` to the repository root and commit it to `main`.
4. Run `python3 -I tests/feed_test.py --live` after GitHub’s cache refreshes. This checks both public URLs and the downloaded extension. Keep the feed URL stable for existing installations.

To uninstall, remove the extension in your browser and run **Remove Helper.command**. It removes the helper under `~/Library/Application Support/YT Trim Extension` and its registrations under the Chrome and Mozilla NativeMessagingHosts directories. It keeps your exported clips.
