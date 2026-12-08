# discord-bridge

Routes messages from one Discord user and mentions from peer bots in one guild to the local `ag` inbox. It runs as a systemd user service on Linux with Python 3.11 or later. Inbound text goes to the inbox through `ag --inbox-only` for review.

## Prerequisites

- `ag` linked at `~/.local/bin/ag` (the installer below does this), with an inbox for the `agent` recipient.
- A Discord bot in your guild. In the Developer Portal, enable the **Message Content Intent**.
- Bot permissions in the target guild/channels: View Channel, Send Messages (Send Messages in Threads for threads), Attach Files.
- Your Discord user ID, the guild ID and, optionally, the allowed channel and peer bot IDs (Developer Mode > Copy ID).

## Install or update

Run from the repository root. The installer uses `python3.11` by default; set `BRIDGE_PYTHON` to use a different Python 3.11 or later executable.

```sh
./install.sh --discord-bridge
```

It links `~/.local/bin/ag` to the checkout, creates the venv in `~/.local/share/discord-bridge` (mode 0700), installs `requirements.lock`, and copies `bridge.py` there (0600), the launcher to `~/.local/bin/discord-bridge` (0755) and the unit to `~/.config/systemd/user/discord-bridge.service` (0644). It does not reload, enable or restart the service. The bridge files are copies: after pulling bridge changes, run it again and restart the service.

An existing env file is never overwritten; a missing one is created from `env.example` with mode 0600 in `~/.config/discord-bridge` (mode 0700). Edit it and fill in the values (`$EDITOR ~/.config/discord-bridge/env`):

- `DISCORD_BOT_TOKEN`, `DISCORD_ALLOWED_USER_ID`, `DISCORD_GUILD_ID`: required.
- `DISCORD_CHANNEL_ID`: optional single text channel ID or comma-separated list of text channel IDs. A blank value keeps guild-wide routing. Each pinned channel needs View Channel and Send Messages permissions for the bridge bot. A failed check pauses that channel; the bridge does not replay messages missed while paused. Everyone who can view a channel can see replies posted there.
- `DISCORD_ALLOWED_BOT_IDS`: optional comma-separated list of peer bot user IDs. Leave it blank in a private guild where you control which bots can join. In that case, any peer bot can submit a message by explicitly mentioning the bridge bot in the configured guild and an allowed channel. Set the list to restrict peer access by bot ID, especially in a shared guild. The bridge uses its own Discord identity from the connection and ignores its own messages, webhooks, and forwarded messages. Mentions from other human users do not grant access.
- `DISCORD_PRIVATE_PROJECTS`: local list of private project names or path fragments, separated by commas. Populate it on hosts with private projects and include any aliases. The bridge checks these entries in attachment paths and in reply and attachment text, ignoring case.
- `DISCORD_IDLE_FLUSH_SECONDS`: optional positive whole number of seconds (1 to 86400); blank or missing means 20.

The file must be a regular file you own with mode 0600. Check it without connecting to Discord, then enable and start the service:

```sh
~/.local/bin/discord-bridge check
systemctl --user daemon-reload
systemctl --user enable discord-bridge.service
systemctl --user restart discord-bridge.service
systemctl --user is-active discord-bridge.service
```

Run only `discord-bridge.service` under systemd. The active coordinator session
must launch and rearm `ag watch --once` as its own background tool call, as
described in [Monitor Discord](../../manager.md#monitor-discord).

## Inbound batching

The bridge sends one inbox payload per sender and channel after the idle period. It includes ordered message IDs, the channel ID, the author's username, user ID and bot flag, and the message text joined by newlines. Each accepted message restarts its own batch's timer. A typing event from the allowed user also extends that user's pending batch in the same channel. Discord sends no typing-stop event, so the timer uses the latest observed activity. Operational instructions in all inbound messages, including peer bot mentions, remain subject to local review and authorization.

The bridge checks deadlines once a second. Waiting messages survive restarts without an early flush. Up to 100 messages can wait; if the backlog is full, the bridge sends a busy notice. If delivery may have failed, check the inbox before resending; the bridge does not retry an uncertain write.

## Replying

```sh
printf '%s\n' 'Reviewed reply' | ~/.local/bin/discord-bridge reply
printf '%s\n' 'Short caption' | ~/.local/bin/discord-bridge reply --file ./report.md
```

Use `--channel ID` to select a destination, including when replying to a peer in a shared channel. With one pin, replies default to that channel. With multiple pins or guild-wide routing, they default to the allowed user's most recent channel; peer mentions do not change that default. The bridge keeps separate queues for different sets of pinned channels, so drain the existing queues before changing the set.

Attachments must be UTF-8 `.md`, `.markdown`, `.txt` or `.text` files up to 8 MiB. The bridge redacts common secrets before queueing and refuses SSH, env and private project paths, files with other hard links, and private keys. Standard input is an optional caption (one message).

## Tests

Offline; needs no Discord, installed `ag` or installed bridge. Run from this directory with the venv from above:

```sh
~/.local/share/discord-bridge/venv/bin/python -B -m unittest -v
```
