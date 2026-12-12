# ReelKit

**Paste a link. Keep the video.**
Free · no account · no ads · Mac, Windows and Linux.
Powered by [yt-dlp](https://github.com/yt-dlp/yt-dlp) and [FFmpeg](https://ffmpeg.org), set up for you in one click.

![ReelKit in 30 seconds](docs/img/demo.gif)

## Install

**First, download it:** on GitHub click **Code → Download ZIP**, then open the ZIP.

![Click Code, then Download ZIP](docs/img/download.png)

Then pick your computer. **Way 1** types one line and never asks anything. **Way 2** is a double-click, and your computer asks you to allow it once.

### Mac

![Mac, way 1: open Terminal, type bash, drag the start file in, press Enter](docs/img/mac-terminal.png)

Type `bash` and a space, drag **Start ReelKit (Mac).command** into the Terminal window, press Enter.

<details><summary><b>Way 2 · Double-click</b></summary>

![Mac, way 2: Done, then Open Anyway in Privacy & Security, then Open](docs/img/mac-allow.png)

No **Open Anyway** button? Use Way 1.
</details>

### Windows

![Windows, way 1: in the folder's address bar type the command and press Enter](docs/img/win-terminal.png)

```
cmd /c "Start ReelKit (Windows).bat"
```

<details><summary><b>Way 2 · Double-click</b></summary>

![Windows, way 2: More info, then Run anyway](docs/img/win-allow.png)
</details>

### Linux

![Linux, way 1: Open in Terminal, type the command, press Enter](docs/img/linux-terminal.png)

```
bash "Start ReelKit (Linux).sh"
```

<details><summary><b>Way 2 · Double-click</b></summary>

![Linux, way 2: make it executable, then Run as a Program](docs/img/linux-allow.png)
</details>

### The first start

![The first start takes a few minutes; keep the window open](docs/img/first-start.png)

Only the first time takes a few minutes. After that ReelKit opens in seconds. To open it again later, repeat your way's last step.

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

### YouTube says "Sign in to confirm you're not a bot"

**What's happening:** this isn't ReelKit, and your computer isn't in trouble. YouTube sometimes stops answering download tools from an internet connection it sees a lot of downloads from, and asks it to prove it's a person. It happens to every tool built on yt-dlp, and more often on shared, office or VPN connections.

**What to do:**

1. Make sure you're logged in to YouTube in a browser on this computer (any Google account works).
2. When the message shows, click that browser's name under **Use the login from**. ReelKit tries again by itself.
   - **Mac:** if your Mac asks to let ReelKit use the browser's saved data, click **Always Allow**.
   - **Windows:** use Firefox if you can, or close Chrome / Edge first (they lock their logins while open).
3. Still blocked? Wait a few hours, switch off your VPN, or try another network. It usually clears up on its own.

ReelKit reads the login on your computer only, to open the video the way your browser would. It never sends it anywhere else. To stop using it, go to **The Desk → Sites that need a login → Nobody**.

### A download asks for a login

Private, age-limited and members-only videos (and some Instagram posts) only open when you're logged in. ReelKit shows the same **Use the login from** buttons: pick the browser where you're logged in to that site.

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

## Under the hood

ReelKit is a friendly face on free, open-source tools. All the credit for reading 1,800+ sites goes to them:

| Tool | What it does in ReelKit |
| --- | --- |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | The video engine: finds and downloads the video or audio from each site. Updated automatically. |
| [FFmpeg](https://ffmpeg.org) (via [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg)) | Joins video and sound into one MP4, converts audio to MP3, M4A or WAV, makes the cover image |
| [Deno](https://deno.com) | Lets yt-dlp handle YouTube's player code |
| [uv](https://github.com/astral-sh/uv) | Installs a private copy of Python and everything else, without touching your system |
| [Python](https://www.python.org), [Flask](https://flask.palletsprojects.com) and [Waitress](https://github.com/Pylons/waitress) | Run the small local server behind the page, only reachable from your own computer |
| [Send2Trash](https://github.com/arsenetar/send2trash) | "Move to trash" sends files to your real trash, so you can get them back |

The page itself is plain HTML, CSS and JavaScript, with no outside fonts, trackers or analytics.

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
