#!/bin/bash
set -e

echo "=========================================="
echo " BetterCof Build Script (Linux)"
echo "=========================================="
echo

if ! command -v python3 &>/dev/null; then
    echo "[ERROR] python3 not found"
    exit 1
fi

if ! command -v pip3 &>/dev/null; then
    echo "[ERROR] pip3 not found"
    exit 1
fi

echo "[1/3] Installing dependencies..."
pip3 install -r requirements.txt
echo "      Done."
echo

echo "[2/3] Cleaning previous builds..."
rm -rf dist build
echo "      Done."
echo

echo "[3/3] Building with PyInstaller..."
pyinstaller BetterCof.spec
echo "      Done."
echo

echo "=========================================="
echo " Build completed!"
echo " Output: dist/BetterCof"
echo "=========================================="
