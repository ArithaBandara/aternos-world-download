#!/bin/bash
set -e

cd "$(dirname "$0")"

SUDO=""
[ "$(id -u)" -ne 0 ] && SUDO="sudo"

VENV_DIR="./venv"

echo "[+] Installing system dependencies..."

$SUDO apt-get update

$SUDO apt-get install -y \
    libgtk-3-0 \
    libdbus-glib-1-2 \
    libx11-xcb1 \
    wget \
    xz-utils \
    python3 \
    python3-pip \
    python3-venv

# --------------------------------
# Install Firefox
# --------------------------------

if [ ! -x ./firefox/firefox ]; then
    echo "[+] Downloading Firefox..."

    wget -O firefox.tar.xz \
        "https://download.mozilla.org/?product=firefox-latest&os=linux64&lang=en-US"

    echo "[+] Extracting Firefox..."

    tar -xf firefox.tar.xz
    rm firefox.tar.xz
fi

echo "[+] Checking Firefox installation..."

./firefox/firefox --version

# --------------------------------
# Setup Python virtual environment
# --------------------------------

echo "[+] Creating Python virtual environment..."

if [ ! -d "$VENV_DIR" ]; then
    python3 -m venv "$VENV_DIR"
fi

echo "[+] Upgrading pip..."

"$VENV_DIR/bin/python" -m pip install --upgrade pip

# --------------------------------
# Install Python dependencies
# --------------------------------

echo "[+] Installing Python packages..."

"$VENV_DIR/bin/python" -m pip install -r requirements.txt

echo ""
echo "[+] Setup completed successfully!"
echo "[+] Firefox: ./firefox/firefox"
echo "[+] Python: ./venv/bin/python"
echo "[+] Virtual environment: ./venv"
