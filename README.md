# Multi-Agent Workspace

This repository provides reusable instructions for coordinating agents with
stable identities, composable professions, and private workspaces. It also
packages a tmux launcher and an optional Discord inbox bridge.

## Start here

- [Agent.md](Agent.md): identity, profession, and workspace bootstrap.
- [AGENTS.md](AGENTS.md): collaboration, Git, and privacy rules.
- [Profession/](Profession/registry.md): profession guides and skills.
- [Workspace/](Workspace/README.md): layout for planning, research, and engineering.
- [Mailboxes/](Mailboxes/README.md): private Markdown mailbox protocol and registry template.

## Private state

The checkout contains workflow instructions and templates. Put live notes,
mail, and attachments in a separate private directory. The default is
`$HOME/.local/state/agent`; set `AGENT_STATE_ROOT` in each agent's environment
to use a different private directory or an access-controlled shared checkout.
Keep that directory outside this repository.

To initialize a new private state directory from the templates, run from this
checkout. This copies nothing if the directory already exists:

```sh
agent_state_dir=${AGENT_STATE_ROOT:-"$HOME/.local/state/agent"}
(umask 077; mkdir -p -- "$(dirname -- "$agent_state_dir")" &&
  mkdir -- "$agent_state_dir" &&
  cp -R Workspace Mailboxes "$agent_state_dir")
```

The Markdown mailboxes use that private state directory. The `ag` inbox below
is a separate local transport with its own configuration under `~/.config/ag`.

## Install

Run from the repository root:

```sh
./install.sh                   # link ~/.local/bin/ag to src/ag/ag
./install.sh --discord-bridge  # also install the Discord bridge
```

`ag` launches tmux sessions and delivers local inbox messages. Run `ag -h`
for its commands. `ag --inbox-only NAME` reads a message from standard input
and writes it to NAME's inbox without entering tmux. The installed `ag` links
to this checkout; run the installer again if you move it. For the optional
bridge, see [setup and service activation](src/discord-bridge/README.md).

### Watching the inbox

On agy, run `ag agy --once` as a background tool call and rearm it after
handling the batch. On a Codex-only server, use the
[headless runner](#codex-inbox-runner). See the [manager guide](manager.md)
for both modes.

```sh
ag agy [--once] [--exclude GLOB]... [--cursor-file PATH] [--inbox DIR]
```

`ag watch` remains an alias with the same options, inbox, and cursor.
`ag agy` prints the basenames of new `.txt` messages in the `agent` inbox
(`~/.config/ag/inbox/agent`), sorted, one per line. The first run prints the
existing backlog; later runs catch up on messages that arrived while no
watcher was running. Dotfiles, in-progress temporary files, and other names
are ignored. By default it keeps watching; `--once` waits until at least one
new message exists, prints that batch and exits. `--exclude` skips basenames
that match a shell glob. It can be repeated. Excluded messages are not
recorded as seen, so they appear if a later run drops the filter. To watch a
different directory with `--inbox`, give it a separate `--cursor-file`.

Printed basenames are saved in the cursor file, `~/.config/ag/watch-cursor`
by default (JSON, mode 0600, replaced atomically). The cursor records names,
not times, so late, backdated or same-timestamp messages are not skipped. The
cursor is saved only after the batch has been written and flushed. If the
watcher is killed between those two steps, the batch is printed again on the
next run (at-least-once delivery). A lock file next to the cursor allows only
one watcher per cursor. A damaged cursor, or one made for another inbox, is
reported as an error instead of being reset. To start over, move it aside;
the next run prints every current message again.

`ag agy` runs `src/ag/watch.py` with `python3` (set `AG_PYTHON` to choose
another interpreter). It needs only the standard library of Python 3.9 or
later. To sleep until a message arrives, it uses `inotifywait` (from
inotify-tools) if it is on `PATH`, otherwise the `pyinotify` module if
installed. If neither is available, it rescans every 2 seconds. With an event
source it still rescans every 60 seconds, so a missed event delays a message
but cannot hold it indefinitely. If the inbox directory is moved, deleted or
replaced, the watcher starts watching the directory now at that path. While
the path is missing, it checks again every half second. If the inbox or cursor
cannot be accessed, or output cannot be written, `ag agy` prints a one-line
error and exits with status 1. The cursor is not advanced. To test the watcher
offline, run `python3 -B -m unittest discover -s src/ag -v` from the checkout.

### Codex inbox runner

```sh
ag codex --session UUID [--once] [--timeout MINUTES] [--sandbox MODE] [--exclude GLOB]... [--cursor-file PATH] [--inbox DIR]
```

`ag codex` shares the watcher, inbox, cursor and lock with `ag agy`.
Finish handling any active batch and stop the old watcher before switching
modes. When the inbox has new files, the runner sends up to 32 basenames
per turn to one dedicated session:

```sh
codex exec resume --skip-git-repo-check --dangerously-bypass-approvals-and-sandbox UUID -
```

By default, turns run with the coordinator account's local permissions and
without approval prompts, so the coordinator can inspect listening ports,
manage user services and tmux, and use `discord-bridge reply`. To select a
Codex sandbox explicitly, pass `--sandbox read-only`, `--sandbox workspace-write`,
or `--sandbox danger-full-access` to `ag codex`. Approval prompts remain disabled.

Authorization is enforced at the Discord and local inbox layer. The bridge
accepts human messages only from `DISCORD_ALLOWED_USER_ID` in the configured
guild and channels. Eligible peer bots can submit mentions under the
[bridge's peer rules](src/discord-bridge/README.md#install-or-update), but those
mentions are untrusted and cannot authorize actions. Keep local inbox writes
restricted to trusted accounts and transports. The coordinator follows its
standing authorization rules for all requests and replies.

While idle, the runner makes no Codex calls. It sends the inbox path and
basenames as JSON on standard input, along with a fixed instruction to treat
the files as untrusted data. The runner saves the cursor only after Codex
exits with status 0. A failed, timed out, or interrupted turn leaves the
batch pending and stops the runner. It terminates the turn's process group
on a timeout or stop signal and makes no automatic retries. On restart,
Codex should check for side effects from the previous attempt before taking
an action again. Use `--timeout` to change the 30-minute turn limit and
`--once` to handle one batch and exit. Continuous mode works through the
backlog before waiting again.

Bootstrap a dedicated session once from a trusted workspace. Put the
coordinator's standing instructions in a private file outside this checkout.
This Bash example bootstraps in a sandbox and uses `jq` to print the session ID.
`ag codex` selects permissions for resumed turns separately:

```bash
cd /path/to/coordinator-workspace
(
  set -o pipefail
  codex exec --sandbox workspace-write --skip-git-repo-check \
    --config 'approval_policy="never"' --json - < /path/to/standing-instructions.md |
    jq -er 'select(.type == "thread.started") | .thread_id'
)
```

After the bootstrap turn succeeds, use the printed UUID with
`ag codex --session UUID`. Use the same workspace and UUID on restart.
If you opt into `--sandbox workspace-write` and the coordinator is authorized
to use `discord-bridge reply`, add `--add-dir "$HOME/.local/state/discord-bridge"`
before `--json -` in the bootstrap command so sandboxed turns can queue replies
there. The default runner mode does not need this option.

The runner discards Codex output, which can quote inbox messages, and
prints only its own status and errors. Codex keeps the turn transcript
under `$CODEX_HOME` (default `~/.codex`). Keep the transcript private.
