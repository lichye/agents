#!/bin/sh
# Link ~/.local/bin/ag to this checkout; --discord-bridge also installs the Discord bridge.
# Service activation stays manual (see src/discord-bridge/README.md).
# `ag watch` runs src/ag/watch.py through the link. Python 3.9+ is required;
# inotifywait or pyinotify are optional. Never creates or resets the inbox or watch cursor.
set -eu
case "$#:$*" in
  0:) bridge= ;;
  1:--discord-bridge) bridge=1 ;;
  *) echo 'Usage: ./install.sh [--discord-bridge]' >&2; exit 2 ;;
esac
repo=$(cd -- "$(dirname -- "$0")" && pwd -P)

mkdir -p "$HOME/.local/bin"
ln -sfnT "$repo/src/ag/ag" "$HOME/.local/bin/ag"
echo "Linked ~/.local/bin/ag to $repo/src/ag/ag"
command -v "${AG_PYTHON:-python3}" >/dev/null ||
    echo "Note: ag watch needs ${AG_PYTHON:-python3} (Python 3.9 or later)" >&2
[ -n "$bridge" ] || exit 0

src=$repo/src/discord-bridge
bridge_app=$HOME/.local/share/discord-bridge
bridge_config=$HOME/.config/discord-bridge
mkdir -p "$HOME/.config/systemd/user"
install -d -m 0700 "$bridge_app" "$bridge_config"
"${BRIDGE_PYTHON:-python3.11}" -m venv "$bridge_app/venv"
"$bridge_app/venv/bin/python" -m pip install -r "$src/requirements.lock"
install -m 0600 "$src/bridge.py" "$bridge_app/bridge.py"
install -m 0755 "$src/discord-bridge" "$HOME/.local/bin/discord-bridge"
install -m 0644 "$src/discord-bridge.service" "$HOME/.config/systemd/user/discord-bridge.service"
if [ ! -e "$bridge_config/env" ] && [ ! -L "$bridge_config/env" ]; then
    install -m 0600 "$src/env.example" "$bridge_config/env"
fi
