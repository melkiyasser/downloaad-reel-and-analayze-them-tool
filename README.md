# ReelKit

**Paste a link. Keep the video.**

ReelKit saves videos and audio from YouTube, Instagram, TikTok, X, Facebook, Vimeo, SoundCloud, Twitch, Reddit and 1,800+ other sites to your computer. It runs as a page in your browser, but everything happens on your own computer: no account, no ads, no tracking.

- **Video**: an MP4 that plays on every phone and computer, from 360p up to 4K
- **Audio**: MP3 (works everywhere), M4A (original quality) or WAV (for editing)
- **Many at once**: paste a playlist, or fifty links one per line
- **Library**: watch, find and open everything you saved
- **Keeps itself up to date**: the app and its video engine update by themselves

---

## Install (about 5 minutes, only once)

You don't need to know anything technical. You need an internet connection the first time.

### 1. Download

On this page, click the green **Code** button, then **Download ZIP**. Unzip it (double-click the file). You get a folder; rename it **ReelKit** if you like, and put it wherever you want, for example in Documents.

### 2. Start it

| Your computer | Double-click this file |
| --- | --- |
| **Mac** | `Start ReelKit (Mac).command` |
| **Windows** | `Start ReelKit (Windows).bat` |
| **Linux** | `Start ReelKit (Linux).sh` |

The first start sets everything up by itself (a private copy of Python, the video engine and the converter) and takes a few minutes. After that, it opens in seconds.

When it's ready, ReelKit opens in your browser. **Keep the small black window open** while you use it; closing that window quits ReelKit.

#### Mac: "cannot be opened" or "Apple could not verify"

This appears the first time because ReelKit isn't sold on the App Store. You only do this once:

1. Click **Done** (or **OK**) on the message.
2. Open **System Settings → Privacy & Security**, scroll down, and click **Open Anyway** next to "Start ReelKit (Mac).command".
3. Double-click the file again and click **Open**.

(On older Macs: right-click the file, choose **Open**, then click **Open** again.)

#### Windows: "Windows protected your PC"

Click **More info**, then **Run anyway**. You only do this once.

---

## Using it

1. Copy the link of a video (the **Share → Copy link** button on most sites).
2. Paste it in the big box. ReelKit shows the title and picture.
3. Choose **Video** or **Audio**, then press the big button.

Your files go to the **ReelKit** folder inside your **Downloads** folder, one folder per video. You can change that folder on **The Desk** tab.

### When a download asks for a login

Some videos (private ones, age-limited ones, some Instagram posts) only open when you're logged in. On **The Desk**, under *Sites that need a login*, choose the browser where you're logged in to that site and try again. Leave it on *Nobody* the rest of the time.

---

## Updates

ReelKit checks once a day when it starts, and updates itself and its video engine (yt-dlp). Sites change often, so this matters. You can also check by hand on **The Desk**: it shows the engine version you have, the newest one, and an **Update now** button when there's something new. Your library and settings are never touched by an update.

## Uninstall

Delete the ReelKit folder. Your downloads stay in `Downloads/ReelKit` until you delete them too.

## If something goes wrong

- **The first start stopped with an error**: check your internet connection and start it again. If it keeps failing, delete the hidden `.runtime` folder inside the ReelKit folder and start again (on a Mac, press `Cmd + Shift + .` in Finder to see hidden folders).
- **A site stopped working**: go to **The Desk** and press **Check again**, then **Update now** if it appears.
- **"The site is slowing us down"**: wait a few minutes before the next batch.

Please download only what you have the right to keep.

---

## For developers

```
Start ReelKit (*)     one-click launchers; all of them run launcher/start.sh or launcher/start.ps1
launcher/             installs uv into .runtime/, then Python 3.12 and requirements.txt into .runtime/venv
reelkit/              the app: a small Flask server (waitress) on 127.0.0.1 plus a plain HTML/CSS/JS page
  media.py            yt-dlp and ffmpeg
  jobs.py             the download queue (one at a time, in order)
  library.py          one folder per download, with reelkit.json beside the files
  updates.py          daily update of the app (from this repository's main branch) and of yt-dlp
  web/                the page
VERSION               bump it to ship an update: every installed copy picks it up on its next start
```

Run it from a checkout with `bash launcher/start.sh`. A git checkout never updates itself from the zip, so `git pull` stays in charge. The server exits with code 3 to ask the launcher to reinstall packages and restart, which is how in-app updates apply.
