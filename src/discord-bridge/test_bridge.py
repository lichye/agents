"""Offline tests for trust boundaries and transport failures."""

import asyncio
from dataclasses import replace
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, Mock, patch

import discord

import bridge

CHANNEL, OTHER, BOT, PEER, FOREIGN = (10**17 + i for i in range(3, 8))
CONFIG = bridge.Config("testtoken" * 6, 10**17 + 1, 10**17 + 2, (CHANNEL,))
USER = NS(id=CONFIG.user, bot=False, name="member")
PEER_AUTHOR = NS(id=PEER, bot=True, name="peer")
PRIVATE = bridge.private_terms(" Sample-Alpha,sample-beta ,,sample-gamma,sample-delta,sample-epsilon,sample alpha,")


class GatewayTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "outbox.sqlite3"
        self.now = 1000.0  # controlled clock: tests never sleep
        self.store = self.new_store()
        self.bot = bridge.Bridge(CONFIG, self.store)
        self.addAsyncCleanup(self.bot.close)
        self.bot._connection.user = NS(id=BOT)  # Cached identity set by Discord READY.
        self.guild = NS(id=CONFIG.guild, default_role=object(), me=object())
        self.channel = Mock(spec=discord.TextChannel, id=CHANNEL, guild=self.guild,
                            type=discord.ChannelType.text, send=AsyncMock())
        self.bot_view = True  # @everyone can always view the pinned channel; tests toggle only the bot.
        self.channel.permissions_for.side_effect = lambda target: NS(
            view_channel=self.bot_view or target is not self.guild.me, send_messages=True)
        self.bot.get_channel = Mock(return_value=self.channel)
        self.bot.is_ready = Mock(return_value=True)

    def new_store(self, path=None):
        return bridge.Store(path or self.path, clock=lambda: self.now)

    async def flush_at(self, seconds):
        self.now += seconds
        await self.bot.flush()

    def guild_mode(self):
        self.bot.config = bridge.Config(CONFIG.token, CONFIG.user, CONFIG.guild)
        thread = Mock(spec=discord.Thread, id=OTHER, guild=self.guild, send=AsyncMock())
        thread.parent = self.channel
        thread.permissions_for.return_value = NS(view_channel=True, send_messages_in_threads=True)
        self.bot.get_channel.side_effect = {CHANNEL: self.channel, OTHER: thread}.get
        return thread

    def typing(self, **changes):
        fields = dict(guild_id=CONFIG.guild, user_id=CONFIG.user, channel_id=CHANNEL)
        return NS(**(fields | changes))

    def message(self, **changes):
        fields = dict(id=999, guild=self.guild, channel=self.channel, author=USER, mentions=[],
                      webhook_id=None, message_snapshots=[], type=discord.MessageType.default, content="Hello")
        return NS(**(fields | changes))

    async def test_rejects_outside_allowlist_and_nonchat_events(self):
        with patch.object(bridge, "deliver_to_ag") as ag:
            for changes in ({"guild": None}, {"guild": NS(id=OTHER)}, {"channel": NS(id=OTHER)},
                            {"author": NS(id=OTHER, bot=False)}, {"author": NS(id=CONFIG.user, bot=True)},
                            {"webhook_id": OTHER}, {"message_snapshots": [object()]},
                            {"type": discord.MessageType.pins_add}, {"content": " \x1b\n"}):
                with self.subTest(changes=changes):
                    await self.bot.on_message(self.message(**changes))
            await self.flush_at(1000)
            ag.assert_not_called()
        self.channel.send.assert_not_awaited()
        self.assertIsNone(self.store.last_channel())
        self.assertIsNone(self.store.take_due())

    async def test_peer_mentions_are_filtered_by_sender_guild_channel_and_message_kind(self):
        mention = f"<@{BOT}> hello"
        with patch.object(bridge, "deliver_to_ag") as ag:
            for changes in ({"content": "hello"}, {"content": f"<@{FOREIGN}> hello"},
                            {"author": NS(id=BOT, bot=True, name="self")},
                            {"author": NS(id=BOT, bot=False, name="self")},
                            {"author": NS(id=PEER, bot=False, name="stranger")},
                            {"guild": None}, {"guild": NS(id=FOREIGN)}, {"channel": NS(id=OTHER)},
                            {"webhook_id": FOREIGN}, {"message_snapshots": [object()]}):
                with self.subTest(changes=changes):
                    await self.bot.on_message(self.message(**(dict(author=PEER_AUTHOR, content=mention) | changes)))
            self.bot._connection.user = None
            await self.bot.on_message(self.message(author=PEER_AUTHOR, content=mention))
            self.bot._connection.user = NS(id=BOT)
            await self.flush_at(20)
            ag.assert_not_called()
            for message_id, (content, mentions) in enumerate(
                    ((mention, []), (f"<@!{BOT}> again", []), ("Discord lists the mention", [NS(id=BOT)])), 1000):
                await self.bot.on_message(self.message(id=message_id, author=PEER_AUTHOR, content=content,
                                                       mentions=mentions))
            await self.flush_at(20)
            ag.assert_called_once_with(["1000", "1001", "1002"], CHANNEL,
                                       f"{mention}\n<@!{BOT}> again\nDiscord lists the mention", PEER, "peer", True)
        self.assertIsNone(self.store.last_channel())

    async def test_bot_allowlist_keeps_peer_batches_separate_from_each_other_and_the_user(self):
        mention = f"<@{BOT}> help"
        another = NS(id=OTHER, bot=True, name="other bot")
        blocked = NS(id=FOREIGN, bot=True, name="blocked")
        self.bot.config = replace(CONFIG, allowed_bots=(PEER, OTHER))
        with patch.object(bridge.subprocess, "run") as run:
            await self.bot.on_message(self.message(id=1000, author=PEER_AUTHOR, content=mention))  # due 20
            await self.bot.on_message(self.message(id=1001, author=blocked, content=mention))
            self.now += 1
            await self.bot.on_message(self.message(id=1002, author=another, content=mention))  # due 21
            await self.bot.on_message(self.message(id=1003, content="human request"))  # due 21
            self.now += 1
            await self.bot.on_message(self.message(id=1004, author=PEER_AUTHOR, content=mention))  # due 22
            self.now += 17
            await self.bot.on_raw_typing(self.typing())  # only the human batch moves to 39
            self.bot.store = self.new_store()
            await self.flush_at(1)
            run.assert_not_called()
            await self.flush_at(1)
            run.assert_called_once()
            await self.flush_at(1)
            self.assertEqual(run.call_count, 2)
            await self.flush_at(17)
            self.assertEqual(run.call_count, 3)
        for call, (author, ids, content) in zip(run.call_args_list, (
                (another, "ID: 1002", mention), (PEER_AUTHOR, "IDs: 1000, 1004", f"{mention}\n{mention}"),
                (USER, "ID: 1003", "human request")), strict=True):
            payload = call.kwargs["input"]
            self.assertIn(f"Discord message {ids}\nDiscord channel ID: {CHANNEL}\n", payload)
            self.assertIn(f"Discord author ID: {author.id}\nDiscord author bot: {json.dumps(author.bot)}\n", payload)
            self.assertIn(f"Discord author username (JSON): {json.dumps(author.name)}\n", payload)
            self.assertEqual(json.loads(payload.splitlines()[-1]), content)

    async def test_multiple_pins_keep_healthy_channels_working_and_exclude_other_channels(self):
        self.bot.config = replace(CONFIG, channels=(CHANNEL, OTHER))
        shared = Mock(spec=discord.TextChannel, id=OTHER, guild=self.guild, type=discord.ChannelType.text,
                      send=AsyncMock())
        shared.permissions_for.return_value = NS(view_channel=True, send_messages=True)
        self.bot.get_channel.side_effect = {CHANNEL: self.channel, OTHER: shared}.get
        mention = f"<@{BOT}> in the shared channel"
        with patch.object(bridge, "deliver_to_ag") as ag:
            await self.bot.on_message(self.message(id=1000))
            await self.bot.on_message(self.message(id=1001, channel=shared, author=PEER_AUTHOR, content=mention))
            await self.bot.on_message(self.message(id=1002, channel=NS(id=FOREIGN), author=PEER_AUTHOR, content=mention))
            self.bot_view = False
            await self.flush_at(20)
            ag.assert_called_once_with(["1001"], OTHER, mention, PEER, "peer", True)
            self.assertEqual(self.store.last_channel(), CHANNEL)
            self.bot_view = True
            await self.flush_at(0)
            self.assertEqual(ag.call_count, 2)
            ag.assert_called_with(["1000"], CHANNEL, "Hello", CONFIG.user, USER.name, False)

    async def test_guild_routing_tracks_latest_message_and_keeps_queued_destinations(self):
        thread = self.guild_mode()  # Guild routing also accepts channels visible to @everyone.
        with patch.object(bridge, "deliver_to_ag") as ag:
            await self.bot.on_message(self.message(id=100, guild=NS(id=OTHER)))
            await self.bot.on_message(self.message(id=200, author=NS(id=OTHER, bot=False)))
            await self.bot.on_message(self.message(id=300))
            self.store.queue("Channel reply", CONFIG.token, self.store.last_channel())
            self.now += 1
            await self.bot.on_message(self.message(id=400, channel=thread))
            self.now += 1
            await self.bot.on_message(self.message(id=350))
            await self.bot.on_message(self.message(id=300))
            await self.flush_at(25)
            self.assertEqual([call.args[:3] for call in ag.call_args_list],
                             [(["400"], OTHER, "Hello"), (["300", "350"], CHANNEL, "Hello\nHello")])
        self.bot.store = self.store = self.new_store()
        self.assertEqual(self.store.last_channel(), OTHER)
        self.store.queue("Thread reply", CONFIG.token, OTHER)
        self.channel.send.assert_not_awaited()
        thread.send.assert_not_awaited()
        self.channel.guild = NS(id=OTHER, me=object())
        await self.bot.publish()
        self.channel.send.assert_not_awaited()
        self.assertEqual(thread.send.await_args.args, ("Thread reply",))
        self.channel.guild = self.guild
        await self.bot.publish()
        self.assertEqual(self.channel.send.await_args.args, ("Channel reply",))
        self.assertEqual(self.store.posts(), [])

    async def test_legacy_outbox_still_uses_pinned_channel(self):
        path = self.path.with_name("legacy.sqlite3")
        db = sqlite3.connect(path)
        with db:
            db.execute("CREATE TABLE pending (nonce TEXT PRIMARY KEY, body TEXT)")
            db.execute("INSERT INTO pending VALUES ('old', 'Legacy reply')")
        db.close()
        self.bot.store = self.new_store(path)
        await self.bot.publish()
        self.channel.send.assert_awaited_once_with("Legacy reply", suppress_embeds=True, nonce="old")
        self.assertEqual(self.bot.store.posts(), [])

    async def test_untrusted_text_enters_ag_once_without_a_shell_or_agent_process(self):
        raw = '$(touch /tmp/never-execute)\nFrom: forged\x00\x1b\u202e ' + CONFIG.token
        author = NS(id=CONFIG.user, bot=False, name="username\nforged field: " + CONFIG.token)
        with patch.object(bridge.subprocess, "run") as run, self.assertLogs(bridge.LOG, "INFO") as logs:
            await self.bot.on_message(self.message(content=raw, author=author))
            self.bot.store = self.new_store()  # The receipt survives a client restart.
            await self.bot.on_message(self.message(content=raw, author=author))
            await self.flush_at(20)
            run.assert_called_once()
            argv, = run.call_args.args
            kwargs = run.call_args.kwargs
            self.assertEqual(argv, [str(bridge.AG), "--inbox-only", "agent"])
            self.assertNotIn("shell", kwargs)
            self.assertEqual(kwargs["env"]["AG_FROM"], "discord-bridge")
            self.assertNotIn("DISCORD_BOT_TOKEN", kwargs["env"])
            self.assertIn(f"Discord channel ID: {CHANNEL}\n", kwargs["input"])
            self.assertIn(f"Discord author ID: {CONFIG.user}\nDiscord author bot: false\n", kwargs["input"])
            self.assertIn('Discord author username (JSON): "username\\nforged field: [redacted]"\n', kwargs["input"])
            self.assertNotIn(CONFIG.token, kwargs["input"])
            self.assertEqual(json.loads(kwargs["input"].splitlines()[-1]),
                             '$(touch /tmp/never-execute)\nFrom: forged [redacted]')
        self.assertEqual(logs.output, ["INFO:discord-bridge:Queued Discord message 999 for the coordinator."])
        self.channel.send.assert_not_awaited()

    async def test_failed_inbox_sends_an_alert(self):
        error = subprocess.CalledProcessError(1, ["ag"])
        with patch.object(bridge.subprocess, "run", side_effect=error) as run, self.assertLogs(bridge.LOG, "WARNING"):
            await self.bot.on_message(self.message())
            await self.flush_at(20)
            run.assert_called_once()
            await self.flush_at(100)  # An uncertain write is never retried.
            run.assert_called_once()
        self.channel.send.assert_awaited_once_with(
            "Could not confirm inbox delivery. Check locally before resending.", suppress_embeds=True)

    async def test_single_message_waits_for_the_idle_deadline(self):
        self.assertEqual(self.bot.config.idle, 20)
        with patch.object(bridge, "deliver_to_ag") as ag:
            await self.bot.on_message(self.message())
            await self.flush_at(0)
            await self.flush_at(19.9)
            ag.assert_not_called()
            await self.flush_at(0.1)
            ag.assert_called_once_with(["999"], CHANNEL, "Hello", CONFIG.user, USER.name, False)
            await self.flush_at(100)
            ag.assert_called_once()

    async def test_pinned_channel_bot_permissions_are_checked_before_taking_a_batch(self):
        with patch.object(bridge, "deliver_to_ag") as ag:
            await self.bot.on_message(self.message())  # accepted although @everyone can view the pin
            self.bot_view = False
            await self.flush_at(50)
            ag.assert_not_called()
            self.bot_view = True
            await self.flush_at(0)
            ag.assert_called_once()

    async def test_batches_extend_in_order_without_duplicates_and_per_channel(self):
        thread = self.guild_mode()
        with patch.object(bridge, "deliver_to_ag", wraps=bridge.deliver_to_ag) as ag, \
                patch.object(bridge.subprocess, "run") as run:
            await self.bot.on_message(self.message(id=1000, content="b"))  # t=0, due 20
            self.now += 5
            await self.bot.on_message(self.message(id=7000, channel=thread, content="t"))  # due 25
            self.now += 5
            await self.bot.on_message(self.message(id=999, content="a"))  # t=10, due 30
            self.now += 5
            await self.bot.on_message(self.message(id=999, content="a"))  # duplicate: no extension
            await self.bot.on_message(self.message(id=1000, content="b"))
            await self.flush_at(9)  # t=24
            ag.assert_not_called()
            await self.flush_at(1)  # t=25
            self.assertEqual([call.args[:3] for call in ag.call_args_list], [(["7000"], OTHER, "t")])
            await self.flush_at(4)  # t=29
            self.assertEqual(ag.call_count, 1)
            await self.flush_at(1)  # t=30
            self.assertEqual(ag.call_args.args[:3], (["999", "1000"], CHANNEL, "a\nb"))
            self.assertEqual(ag.call_count, 2)
            payload = run.call_args.kwargs["input"]
            self.assertIn(f"Discord message IDs: 999, 1000\nDiscord channel ID: {CHANNEL}", payload)
            self.assertEqual(json.loads(payload.splitlines()[-1]), "a\nb")

    async def test_poll_cannot_overtake_a_typing_event_waiting_for_sqlite(self):
        entered, release, took_due = asyncio.Event(), asyncio.Event(), asyncio.Event()
        to_thread = asyncio.to_thread

        async def controlled_worker(func, *args):
            if func == self.store.typing:
                entered.set()
                await release.wait()
            elif func == self.store.take_due:
                took_due.set()
            return await to_thread(func, *args)

        await self.bot.on_message(self.message())
        self.now += 19
        with patch.object(bridge.asyncio, "to_thread", side_effect=controlled_worker), \
                patch.object(bridge, "deliver_to_ag") as ag:
            typing = asyncio.create_task(self.bot.on_raw_typing(self.typing()))
            await asyncio.wait_for(entered.wait(), timeout=2)
            poll = asyncio.create_task(self.flush_at(1))
            try:
                await asyncio.sleep(0)
                self.assertFalse(took_due.is_set())
            finally:
                release.set()
                await asyncio.gather(typing, poll)
            ag.assert_not_called()
            await self.flush_at(20)
            ag.assert_called_once_with(["999"], CHANNEL, "Hello", CONFIG.user, USER.name, False)

    async def test_raw_typing_extends_only_authorized_pending_batches(self):
        thread = self.guild_mode()
        self.assertTrue(self.bot.intents.guild_typing)
        self.assertFalse(self.bot.intents.dm_typing)
        with patch.object(bridge, "deliver_to_ag") as ag:
            await self.bot.on_raw_typing(self.typing())  # typing alone creates nothing
            await self.flush_at(100)
            ag.assert_not_called()
            await self.bot.on_message(self.message())  # t=100, due 120
            self.now += 15
            await self.bot.on_raw_typing(self.typing())  # no cached member needed; due 135
            self.now += 10
            for ignored in (self.typing(user_id=OTHER), self.typing(guild_id=OTHER), self.typing(guild_id=None),
                            self.typing(channel_id=OTHER)):  # t=125, none of these may extend
                await self.bot.on_raw_typing(ignored)
            await self.flush_at(9)  # t=134
            ag.assert_not_called()
            await self.flush_at(1)
            ag.assert_called_once_with(["999"], CHANNEL, "Hello", CONFIG.user, USER.name, False)
            await self.bot.on_raw_typing(self.typing())  # after delivery there is nothing to extend
            await self.flush_at(100)
            ag.assert_called_once()
            self.assertIs(thread, self.bot.get_channel(OTHER))
        self.assertEqual(self.store.typing(CHANNEL), 0)

    async def test_pinned_typing_ignores_other_channels(self):
        with patch.object(bridge, "deliver_to_ag") as ag:
            await self.bot.on_message(self.message())
            self.now += 10
            await self.bot.on_raw_typing(self.typing(channel_id=OTHER))
            await self.flush_at(10)
            ag.assert_called_once()

    async def test_waiting_messages_survive_restart_and_shutdown_does_not_flush(self):
        with patch.object(bridge, "deliver_to_ag") as ag:
            await self.bot.on_message(self.message())
            await self.bot.close()
            ag.assert_not_called()
            self.bot.store = self.new_store()  # simulated restart
            await self.bot.on_message(self.message())  # duplicate receipt is still known
            await self.flush_at(19)
            ag.assert_not_called()
            await self.flush_at(1)
            ag.assert_called_once_with(["999"], CHANNEL, "Hello", CONFIG.user, USER.name, False)

    async def test_legacy_inbound_batch_preserves_body_and_known_author_metadata(self):
        path = self.path.with_name("legacy-inbound.sqlite3")
        db = sqlite3.connect(path)
        with db:
            db.execute("CREATE TABLE inbound (id TEXT PRIMARY KEY, channel TEXT, body TEXT, due REAL)")
            db.execute("INSERT INTO inbound VALUES ('1000', ?, 'Legacy message', 1020)", (str(CHANNEL),))
        db.close()
        self.bot.store = self.new_store(path)
        with patch.object(bridge, "deliver_to_ag") as ag:
            await self.flush_at(20)
            ag.assert_called_once_with(["1000"], CHANNEL, "Legacy message", CONFIG.user, None, False)

    async def test_backlog_limit_rejects_unclaimed_overflow_with_busy_notice(self):
        with patch.object(bridge, "MAX_WAITING", 2), patch.object(bridge, "deliver_to_ag") as ag:
            for message_id in (1, 2, 3):
                await self.bot.on_message(self.message(id=message_id))
            self.channel.send.assert_awaited_once_with(
                "The coordinator inbox is busy. Please try again shortly.", suppress_embeds=True)
            await self.flush_at(20)
            self.assertEqual(ag.call_args.args[0], ["1", "2"])
            await self.bot.on_message(self.message(id=3))  # not claimed earlier, so it is accepted now
            await self.flush_at(20)
            self.assertEqual(ag.call_args.args[0], ["3"])

    async def test_outbox_retry_privacy_and_chunk_size(self):
        with self.assertRaisesRegex(ValueError, "private project"):
            self.store.queue("Review /home/example/Projects/sample-alpha before replying.", CONFIG.token, CHANNEL,
                             private=PRIVATE)
        with self.assertRaisesRegex(ValueError, "private project"):
            self.store.queue("Review ＳＡＭＰＬＥ-Beta first.", CONFIG.token, CHANNEL, private=PRIVATE)
        self.store.queue("Sample-alpha is not listed here.", CONFIG.token, CHANNEL)  # no built-in names
        self.store.sent(self.store.posts()[0][0])
        raw = "😀" * 1200 + " password=hunter-example " + CONFIG.token + " https://example.test/private @everyone"
        self.store.queue(raw, CONFIG.token, CHANNEL)
        original = self.store.posts()
        self.bot_view = False  # missing bot permission pauses the outbox
        await self.bot.publish()
        self.channel.send.assert_not_awaited()
        self.bot_view = True  # @everyone can view the pin; posts are still sent
        self.channel.send.side_effect = OSError("fake transport offline")
        with self.assertLogs(bridge.LOG, "WARNING"):
            await self.bot.publish()
        self.assertEqual(self.store.posts(), original)
        self.channel.send.reset_mock(side_effect=True)
        await self.bot.publish()
        posts = self.channel.send.await_args_list
        self.assertEqual(len(posts), 2)
        self.assertEqual(posts[0].kwargs["nonce"], original[0][0])
        self.assertTrue(all(post.kwargs["suppress_embeds"] for post in posts))
        self.assertTrue(all(len(post.args[0].encode("utf-16-le")) <= 4000 for post in posts))
        self.assertEqual("".join(post.args[0] for post in posts), "😀" * 1200 + " [redacted] [redacted] [redacted] @everyone")
        self.assertEqual(self.bot.allowed_mentions.to_dict(), {"parse": []})
        self.assertEqual(self.store.posts(), [])


    async def test_multipart_upload_and_retry_use_the_screened_copy(self):
        path = self.path.with_name("notes.md")
        path.write_text("    example\n" + "x" * 2500 + f"\npassword={CONFIG.token}\n")
        self.store.queue("", CONFIG.token, CHANNEL, bridge.prepare_attachment(path, CONFIG.token))
        path.unlink()
        nonce, _, _, _ = self.store.posts()[0]
        requests = []

        async def send_message(channel_id, *, params):
            fields = {part["name"]: part["value"] for part in params.multipart}
            requests.append((channel_id, json.loads(fields["payload_json"]), fields["files[0]"].read()))
            if len(requests) == 1:
                raise OSError("offline")

        self.channel._get_channel = AsyncMock(return_value=self.channel)
        self.channel._state = NS(http=NS(send_message=send_message),
                                 allowed_mentions=self.bot.allowed_mentions, create_message=Mock())
        self.channel.send = discord.abc.Messageable.send.__get__(self.channel)
        with self.assertLogs(bridge.LOG, "WARNING"):
            await self.bot.publish()
        self.assertEqual(len(self.store.posts()), 1)
        await self.bot.publish()
        self.assertEqual(len(requests), 2)
        self.assertEqual(requests[0], requests[1])
        channel_id, payload, content = requests[1]
        self.assertEqual(channel_id, CHANNEL)
        self.assertEqual(payload["nonce"], nonce)
        self.assertIsNone(payload["content"])
        self.assertEqual(payload["attachments"], [{"id": 0, "filename": "notes.md"}])
        self.assertEqual(payload["allowed_mentions"], {"parse": []})
        self.assertEqual(content, b"    example\n" + b"x" * 2500 + b"\n[redacted]\n")
        self.assertEqual(self.store.posts(), [])


class AttachmentPrivacyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def write(self, name, content=b"ok\n"):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def prepare(self, path):
        return bridge.prepare_attachment(path, CONFIG.token, PRIVATE)

    def test_private_paths_rejected_before_and_after_resolution(self):
        for name in (".config/discord-bridge/env", ".ssh/notes.md", ".ssh/id_ed25519", "id_rsa.pub", ".env", ".env.local",
                     "bridge.env", "sample-alpha/a.md", "sample-beta/a.md", "sample-gamma/a.md",
                     "sample-delta/a.md", "sample-epsilon/a.md", "a/sample alpha notes.txt"):
            with self.subTest(name=name):
                path = self.write(name)
                with self.assertRaisesRegex(ValueError, "private"):
                    self.prepare(path)
        # An innocent-looking name or relative path that resolves to a private location is also refused.
        target = self.write("sample-alpha/secret.md")
        link = self.dir / "neutral.md"
        link.symlink_to(target)
        with self.assertRaisesRegex(ValueError, "private"):
            self.prepare(link)
        with self.assertRaisesRegex(ValueError, "private"):
            self.prepare(self.dir / "x/../sample-epsilon/missing.md")  # rejected even though it does not exist
        cwd = os.getcwd()
        self.addCleanup(os.chdir, cwd)
        os.chdir(self.dir / ".ssh")
        with self.assertRaisesRegex(ValueError, "private"):
            self.prepare("notes.md")

    def test_file_type_size_and_hardlink_limits(self):
        good = self.write("ok.md", "# Hi\r\nbody​\n".encode())
        self.assertEqual(self.prepare(good), ("ok.md", b"# Hi\nbody\n"))
        os.link(good, self.dir / "second.md")
        with self.assertRaisesRegex(ValueError, "hard links"):
            self.prepare(good)
        fifo = self.dir / "pipe.txt"
        os.mkfifo(fifo)
        with self.assertRaisesRegex(ValueError, "regular"):
            self.prepare(fifo)
        (self.dir / "dir.md").mkdir()
        with self.assertRaisesRegex(ValueError, "regular"):
            self.prepare(self.dir / "dir.md")
        for name, content in (("bin.txt", b"a\x00b"), ("latin.txt", b"\xff\xfe"), ("esc.md", b"\x1b[31m"),
                              ("empty.txt", b"  \n"), ("pic.png", b"ok"), ("noext", b"ok")):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.prepare(self.write(name, content))
        with self.assertRaisesRegex(ValueError, "private project"):
            self.prepare(self.write("project.md", b"About Sample-Alpha"))
        with self.assertRaisesRegex(ValueError, "private project"):
            self.prepare(self.write("project2.md", "About ＳＡＭＰＬＥ-ＢＥＴＡ".encode()))
        self.assertEqual(bridge.prepare_attachment(self.write("open.md", b"About sample-alpha"), CONFIG.token)[0],
                         "open.md")  # no built-in project list
        with self.assertRaisesRegex(ValueError, "Private key"):
            self.prepare(self.write("notes.txt", b"-----BEGIN OPENSSH PRIVATE KEY-----\nplaceholder"))
        big = self.write("big.txt", b"")
        with big.open("r+b") as handle:
            handle.truncate(bridge.MAX_FILE + 1)
        with self.assertRaisesRegex(ValueError, "8 MiB"):
            self.prepare(big)

    def test_redaction_and_safe_filename(self):
        token = CONFIG.token
        text = (f'{{"api_key": "abc def", "Password" : "p\\"w", \'secret\':\'x\'}}\n"access-token":"zzz"\n'
                f"token={token} see https://example.test/a /home/example/x ~/y discord.gg/abc\n")
        name, data = self.prepare(self.write("My notes (v2)!.MD", text.encode()))
        self.assertEqual(name, "My_notes_v2_.md")
        out = data.decode()
        for leaked in ("abc def", "p\\", "zzz", token, "example.test", "example", "discord.gg", "'x'"):
            self.assertNotIn(leaked, out)
        self.assertIn("[redacted]", out)
        self.assertEqual(self.prepare(self.write("password=example.txt"))[0], "attachment.txt")
        self.assertEqual(self.prepare(self.write(f"{'A' * 30}.{'b' * 10}.{'C' * 30}.txt", b"x"))[0], "attachment.txt")
        path = self.write("private project.txt")
        self.assertEqual(bridge.prepare_attachment(path, CONFIG.token, ("private_project",))[0], "attachment.txt")


class LocalTests(unittest.TestCase):
    def test_config_file_is_private_and_not_evaluated(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "env"
            path.write_text(f"DISCORD_BOT_TOKEN={CONFIG.token}\nDISCORD_ALLOWED_USER_ID={CONFIG.user}\n"
                            f"DISCORD_GUILD_ID={CONFIG.guild}\nDISCORD_CHANNEL_ID={CHANNEL}\n")
            with patch.object(bridge, "CONFIG", path):
                path.chmod(0o644)
                with self.assertRaisesRegex(bridge.ConfigError, "mode 600"):
                    bridge.load_config()
                path.chmod(0o600)
                self.assertEqual(bridge.load_config(), CONFIG)
                self.assertEqual(CONFIG.destination, f"{CONFIG.guild}-{CHANNEL}-{CONFIG.user}")
                with path.open("a") as handle:
                    handle.write("DISCORD_PRIVATE_PROJECTS= Ｓample-One , two/Three,,\\Four\n")
                self.assertEqual(bridge.load_config().private, ("sample-one", "two/three", "/four"))
                path.write_text(path.read_text().rsplit("DISCORD_PRIVATE_PROJECTS=", 1)[0])
                required = path.read_text().rsplit("DISCORD_CHANNEL_ID=", 1)[0]
                for option in ("", "DISCORD_CHANNEL_ID=\n"):
                    path.write_text(required + option)
                    self.assertEqual(bridge.load_config().channels, ())
                for value, expected in (("", 20), ("7", 7), ("0020", 20)):
                    path.write_text(required + f"DISCORD_IDLE_FLUSH_SECONDS={value}\n")
                    self.assertEqual(bridge.load_config().idle, expected)
                for value in ("0", "-1", "1.5", "abc", "86401", "9" * 30):
                    path.write_text(required + f"DISCORD_IDLE_FLUSH_SECONDS={value}\n")
                    with self.assertRaisesRegex(bridge.ConfigError, "DISCORD_IDLE_FLUSH_SECONDS"):
                        bridge.load_config()
                path.write_text(required + "DISCORD_CHANNEL_ID=bad\n")
                with self.assertRaisesRegex(bridge.ConfigError, "DISCORD_CHANNEL_ID"):
                    bridge.load_config()
                path.write_text(required + f"DISCORD_CHANNEL_ID={OTHER}, {CHANNEL}, {CHANNEL}\n"
                                f"DISCORD_ALLOWED_BOT_IDS={PEER}, {OTHER}\n")
                multi = bridge.load_config()
                self.assertEqual(multi.channels, (CHANNEL, OTHER))
                self.assertEqual(multi.allowed_bots, (OTHER, PEER))
                path.write_text(required + f"DISCORD_CHANNEL_ID={CHANNEL},{OTHER}\n")
                self.assertEqual(bridge.load_config().destination, multi.destination)
                for value in (",", f"{PEER},", f"{PEER},bad"):
                    path.write_text(required + f"DISCORD_ALLOWED_BOT_IDS={value}\n")
                    with self.assertRaisesRegex(bridge.ConfigError, "DISCORD_ALLOWED_BOT_IDS"):
                        bridge.load_config()
                path.write_text("DISCORD_BOT_TOKEN=$(touch should-not-exist)\n")
                with self.assertRaisesRegex(bridge.ConfigError, "DISCORD_BOT_TOKEN"):
                    bridge.load_config()

    def test_reply_cli_uses_override_or_persisted_channel(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            config = home / ".config/discord-bridge/env"
            config.parent.mkdir(parents=True)
            config.write_text(f"DISCORD_BOT_TOKEN={CONFIG.token}\nDISCORD_ALLOWED_USER_ID={CONFIG.user}\n"
                              f"DISCORD_GUILD_ID={CONFIG.guild}\nDISCORD_CHANNEL_ID=\nDISCORD_PRIVATE_PROJECTS=Sample-Alpha, ,\n")
            config.chmod(0o600)
            state = home / ".local/state/discord-bridge"

            def cli(*args, caption="Reviewed reply", stdin=None):
                return subprocess.run([sys.executable, "-I", "-B", bridge.__file__, *args], input=caption, stdin=stdin,
                                      capture_output=True, text=True, env={**os.environ, "HOME": tmp}, timeout=5)

            self.assertEqual(cli("check").returncode, 0)
            before_inbox = cli("reply")
            self.assertEqual(before_inbox.returncode, 1)
            self.assertIn("No reply channel yet.", before_inbox.stderr)
            self.assertEqual(cli("reply", "--channel", str(OTHER)).returncode, 0)
            config_id = bridge.Config(CONFIG.token, CONFIG.user, CONFIG.guild).destination
            store = bridge.Store(state / f"{config_id}.sqlite3")
            store.claim(100, CHANNEL)
            self.assertEqual(cli("reply").returncode, 0)
            store.claim(200, OTHER)
            self.assertEqual([int(channel) for _, _, channel, _ in store.posts()], [OTHER, CHANNEL])
            doc = home / "report.md"
            doc.write_text("# Report\n")
            reader, writer = os.pipe()
            master, tty = os.openpty()
            for fd in (reader, writer, master, tty):
                self.addCleanup(os.close, fd)
            for stdin in (subprocess.DEVNULL, reader, tty):
                upload = cli("reply", "--file", str(doc), caption=None, stdin=stdin)
                self.assertEqual(upload.returncode, 0, upload.stderr)
            upload = cli("reply", "--file", str(doc), caption=f"Caption {CONFIG.token}")
            self.assertEqual(upload.returncode, 0, upload.stderr)
            uploads = store.posts()[2:]
            self.assertEqual([body for _, body, _, _ in uploads], ["", "", "", "Caption [redacted]"])
            for nonce, _, channel, filename in uploads:
                self.assertEqual((channel, filename, store.attachment(nonce)), (str(OTHER), "report.md", b"# Report\n"))
            self.assertNotEqual(cli("reply", "--file", str(doc), caption="😀" * 1001).returncode, 0)
            refused = cli("reply", "--file", str(config))
            self.assertIn("private", refused.stderr)
            self.assertNotIn(str(config), refused.stderr)
            listed = home / "ＳＡＭＰＬＥ-alpha-notes.md"
            listed.write_text("ok\n")
            self.assertIn("private", cli("reply", "--file", str(listed)).stderr)
            self.assertIn("private project", cli("reply", caption="About SAMPLE-alpha").stderr)
            self.assertEqual(store.posts()[2:], uploads)
            self.assertNotEqual(cli("reply", "--channel", "bad").returncode, 0)
            config.write_text(config.read_text().replace("DISCORD_CHANNEL_ID=\n",
                                                         f"DISCORD_CHANNEL_ID={CHANNEL}\n"))
            self.assertIn("must be listed in DISCORD_CHANNEL_ID", cli("reply", "--channel", str(OTHER)).stderr)
            self.assertEqual(cli("reply").returncode, 0)
            config.write_text(config.read_text().replace(f"DISCORD_CHANNEL_ID={CHANNEL}\n",
                                                         f"DISCORD_CHANNEL_ID={CHANNEL}, {OTHER}\n"))
            self.assertEqual(cli("reply").returncode, 1)
            self.assertEqual(cli("reply", "--channel", str(OTHER)).returncode, 0)
            self.assertIn("must be listed in DISCORD_CHANNEL_ID", cli("reply", "--channel", str(FOREIGN)).stderr)


if __name__ == "__main__":
    unittest.main()
