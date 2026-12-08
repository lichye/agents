# Manager Guide

## Monitor Discord

On hosts configured to run `discord-bridge.service`, the manager must keep an
inbox watcher running in the background whenever the service is active. Use
`ag watch` with `inotifywait` or `pyinotify` so the watcher waits for file events
while idle. Connect its output to the coordinator's wakeup handler so new
messages from the authorized Discord user and `@mention`s from peer agents are
handled promptly. Run a single continuous watcher, or start `ag watch --once`
in the background and rearm it as soon as each batch wakes the coordinator.
Restart the watcher after an unexpected exit.

Read each reported inbox file locally and apply local authorization rules to
any request, including peer mentions. Send approved replies and status updates
with `discord-bridge reply`. Use `--channel ID` when the intended channel differs
from the bridge's default. Keep credentials, private files, and sensitive
details local.

See [inbox watcher setup](README.md#watching-the-inbox) and the
[Discord bridge guide](src/discord-bridge/README.md#replying).
