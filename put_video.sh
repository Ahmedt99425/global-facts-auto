#!/bin/sh
# usage: sh put_video.sh NAME VIDEO.mp4 NOTES.txt
# Puts a finished video on its own branch upload/NAME, ready for the workflow "Send to YouTube". Publishes nothing on YouTube.
set -e
URL="$(git -C "$(dirname "$0")" remote get-url origin)"
VIDEO="$(realpath "$2")"; NOTES="$(realpath "$3")"
D="$(mktemp -d)"; cd "$D"
git init -q -b "upload/$1"
if [ "$(stat -c %s "$VIDEO")" -gt 90000000 ]; then split -b 90m "$VIDEO" video.mp4.; else cp "$VIDEO" video.mp4; fi
cp "$NOTES" notes.txt
git add -A && git -c user.name="${GIT_AUTHOR_NAME:-Claude}" -c user.email="${GIT_AUTHOR_EMAIL:-noreply@anthropic.com}" commit -qm "Video: $1"
git push -q -f "$URL" "upload/$1"
echo "READY upload/$1"
