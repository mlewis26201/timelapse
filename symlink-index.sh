#!/bin/bash
ROOT="$HOME/public_html"
INDEX="$ROOT/index.php"

find "$ROOT" -mindepth 1 -maxdepth 10 -type d | while read -r dir; do
    # Only symlink if index.php does not already exist
    if [ ! -e "$dir/index.php" ]; then
        ln -s "$INDEX" "$dir/index.php"
    fi
done
