#!/bin/bash
set -e
cd "$(dirname "$0")"

SUDO=""
[ "$(id -u)" -ne 0 ] && SUDO="sudo"

echo "Installing dependencies..."
$SUDO apt-get update
$SUDO apt-get install -y libgtk-3-0 libdbus-glib-1-2 wget xz-utils python3 python3-pip

if [ ! -x ./firefox/firefox ]; then
    echo "Downloading Firefox..."
    wget -O firefox.tar.xz "https://download.mozilla.org/?product=firefox-latest&os=linux64&lang=en-US"
    echo "Extracting Firefox..."
    tar -xf firefox.tar.xz
    rm firefox.tar.xz
fi

echo "Checking Firefox installation..."
./firefox/firefox --version

echo "Installing Python packages..."
pip install -r requirements.txt

echo "Setup completed!"
