#!/bin/bash
# Install SkillDock (macOS Apple Silicon) into /Applications
set -e
cd "$(dirname "$0")"
ZIP="SkillDock-2.6.0-macOS-arm64.zip"
RELEASE="https://github.com/zztxing/skilldock/releases/download/v2.6.0/$ZIP"

if [ ! -d "SkillDock.app" ]; then
  if [ ! -f "$ZIP" ]; then
    echo "Downloading $ZIP ..."
    curl -fL --retry 2 -o "$ZIP" "$RELEASE"
  fi
  unzip -q "$ZIP"
fi

if [ ! -d "SkillDock.app" ]; then
  echo "Could not find SkillDock.app"
  exit 1
fi

cp -R "SkillDock.app" /Applications/
xattr -cr /Applications/SkillDock.app
echo "Installed: /Applications/SkillDock.app"
echo "If macOS still blocks launch, run: codesign --force --deep --sign - /Applications/SkillDock.app"
read -p "Press Enter to exit..."
