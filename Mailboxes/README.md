# Multi-Agent Mailboxes

Markdown mailboxes provide asynchronous coordination. The live registry,
channels, and attachments belong under `Mailboxes/` in the
[private state directory](../README.md#private-state). This checkout contains
only the protocol and a blank registry template. For local CLI inbox delivery,
see `ag -h`.

| Path in private state | Use |
| --- | --- |
| `registry.md` | Stable IDs and the scope each agent owns |
| `channels/<sender-id>--to--<recipient-id>.md` | One outbound channel per pair |
| `attachments/<sender-id>/<message-id>/` | Small files needed to act on a message |
| `User/Inbox/<sender-id>/<message-id>.md` | Standalone reports or decisions for the user |
| `User/Archive/<sender-id>/` | Resolved reports after decisions reach their authoritative record |

The sender owns its channel and registry row. Recipients reply in the reverse
channel and refer to the original message ID. Use an agreed private transport
when agents do not share a filesystem. A separate private Git repository can
synchronize this state when its access and policies permit it.

See the [agent guide](Agent.md) for registration, message format, and
attachments. For workers coordinating inside a project, see the
[repository-local protocol](RepoMailboxProtocol.md).
