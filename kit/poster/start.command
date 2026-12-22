#!/bin/zsh
# double-click: starts Dennis Cayne Live's poster if it is off, then opens the page
cd ~/dcl-tools/poster || exit 1
if ! lsof -nP -iTCP:8790 -sTCP:LISTEN >/dev/null; then nohup python3 poster.py serve > poster.log 2>&1 &! ; sleep 1; fi
open http://localhost:8790
