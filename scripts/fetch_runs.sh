#!/bin/sh
# Fetch the public Amplifying claude-code-picks runs at the commit used for the note.
# The repository has no licence file, so its data is downloaded here, not redistributed.
set -e
DIR="$(dirname "$0")/../data/runs"
if [ ! -d "$DIR/.git" ]; then
  git clone --quiet https://github.com/amplifying-ai/claude-code-picks "$DIR"
fi
git -C "$DIR" checkout --quiet 60c74f9725f5347c9d628edbbf7d89d695b6c65d
echo "runs ready in $DIR"
