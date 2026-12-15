# World Downloader

I built this because downloading my Minecraft world from Aternos and re-uploading it to my server was slow and time consuming. The world is a 1.2GB file. I got a free VPS, so now I download the world directly from Aternos onto the VPS instead.

Aternos doesn't have an API for this, so this script does it by controlling a browser. It only does that one job. It is not an API.

**Warning:** Aternos restricts bot access. If you log in with this script too many times, they will show an hCaptcha. Don't run it again and again in a short time. If you get blocked, use a different IP to log in.

## Setup

Ubuntu/Debian:

    chmod +x setup.sh
    ./setup.sh

This installs Firefox and the Python packages. uBlock Origin is downloaded automatically the first time you run the script.

## Find your server name

Open your server list on Aternos. The server name is the bold title on the server card. It is not the `#` ID under it, and not the version.

![server card](images/server-card.png)

In this example the server name is `seleniumcli`.

Open `main.py` and put your server name here:

    SERVER_NAME = "seleniumcli"

## Usage

    python3 main.py

Type your username and password when asked. The world is saved in the `downloads/` folder.

On a VPS with no screen, set `HEADLESS = True` in `main.py`.