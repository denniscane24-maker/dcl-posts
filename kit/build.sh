#!/bin/zsh
# builds "Clip Recorder.app" next to this file (Apple's own compiler, nothing installed). Rebuilding asks for the permission again.
cd "${0:A:h}"; A="Clip Recorder.app/Contents"; mkdir -p "$A/MacOS"
cat > "$A/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?><plist version="1.0"><dict><key>CFBundleIdentifier</key><string>local.dcl.cliprecorder</string><key>CFBundleName</key><string>Clip Recorder</string><key>CFBundleExecutable</key><string>ClipRecorder</string><key>CFBundlePackageType</key><string>APPL</string><key>LSMinimumSystemVersion</key><string>13.0</string><key>NSHighResolutionCapable</key><true/></dict></plist>
P
clang -O1 -fobjc-arc -mmacosx-version-min=13.0 -framework Cocoa -framework WebKit -framework ScreenCaptureKit -framework AVFoundation -framework CoreMedia -framework CoreVideo recorder.m -o "$A/MacOS/ClipRecorder" && codesign -f -s - "Clip Recorder.app" && echo BUILT
