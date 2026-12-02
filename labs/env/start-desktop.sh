#!/usr/bin/env bash
# Start a virtual X display with an XFCE desktop and serve it to a web browser.
# Runs as the container's main process; the browser connects to port 6080.

set -euo pipefail

GEOMETRY="${VNC_GEOMETRY:-1600x900}"

# A stopped container can leave a stale lock behind.
rm -f /tmp/.X1-lock /tmp/.X11-unix/X1

# VNC server on display :1. It only listens inside the container (localhost);
# websockify below is the one port that is published.
Xtigervnc :1 -geometry "$GEOMETRY" -depth 24 -rfbport 5901 \
    -SecurityTypes None -localhost -AlwaysShared &

for _ in $(seq 1 50); do
    [[ -S /tmp/.X11-unix/X1 ]] && break
    sleep 0.2
done

DISPLAY=:1 dbus-launch --exit-with-session startxfce4 > /tmp/xfce.log 2>&1 &

echo "Desktop ready: open http://localhost:6080/vnc.html in your browser"
exec websockify --web /usr/share/novnc 6080 localhost:5901
