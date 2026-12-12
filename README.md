# ReelKit

**Paste a link. Keep the video.**
Free · no account · no ads · Mac, Windows and Linux.

![ReelKit in 30 seconds](docs/img/demo.gif)

## Install

![Step 1: on GitHub, click Code, then Download ZIP](docs/img/install-1.png)
![Step 2: double-click the start file for your computer](docs/img/install-2.png)
![Step 3: allow it once (Mac: Open Anyway, Windows: Run anyway)](docs/img/install-3.png)
![Step 4: the first start takes a few minutes, keep the window open](docs/img/install-4.png)

## Use

**1. Paste a link.** You see the title and picture.

![Paste a link](docs/img/use-1-paste.jpg)

**2. Pick Video or Audio, press the button.**

![Downloading](docs/img/use-2-download.jpg)

**3. It's in your Library** (and in `Downloads/ReelKit`).

![Your library](docs/img/use-3-library.jpg)

That's it. Works with YouTube, Instagram, TikTok, X, Facebook, Vimeo, SoundCloud, Twitch, Reddit and 1,800+ more. Paste a playlist, or many links one per line, to get them all.

---

## More help

### Mac says "Apple could not verify…" and there's no Open Anyway

Open **Terminal**, drag the file `launcher/start.sh` into it, put `bash ` in front, press Enter.

### A download asks for a login

Some videos (private ones, age-limited ones, some Instagram posts) only open when you're logged in. On **The Desk**, under *Sites that need a login*, choose the browser where you're logged in to that site and try again. Leave it on *Nobody* the rest of the time.

### Updates

ReelKit checks once a day when it starts, and updates itself and its video engine (yt-dlp). Sites change often, so this matters. You can also check by hand on **The Desk**: it shows the engine version you have, the newest one, and an **Update now** button when there's something new. Your library and settings are never touched by an update.

### Uninstall

Delete the ReelKit folder. Your downloads stay in `Downloads/ReelKit` until you delete them too.

### If something goes wrong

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
