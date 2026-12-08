# Manager Guide

## Monitor Discord

For Discord inbox monitoring, systemd runs only `discord-bridge.service`.
Do not run `ag watch` as a separate systemd service: its filenames would go
only to the systemd journal, which never wakes the coordinator session.

The active coordinator session must launch `ag watch --once` as its own
background tool call (for example, an asynchronous `run_command` task), with
any needed `--exclude` flags. When new inbox files arrive, the watcher prints
their filenames and exits with status 0. The background tool call's completion
automatically wakes the coordinator.

Read each reported inbox file locally and handle the request under local
authorization rules, including for peer mentions. Send approved replies and
status updates with `discord-bridge reply`. Use `--channel ID` when the intended
channel differs from the bridge's default. Immediately launch the next
`ag watch --once` background tool call after handling the batch and replying.
Restart the watcher after an unexpected exit. Keep credentials, private files,
and sensitive details local.

See [inbox watcher setup](README.md#watching-the-inbox) and the
[Discord bridge guide](src/discord-bridge/README.md#replying).
