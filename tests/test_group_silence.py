import asyncio
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402
from telegram import (  # noqa: E402
    Update, User, BotCommandScopeDefault, BotCommandScopeAllGroupChats,
    BotCommandScopeAllChatAdministrators, BotCommandScopeAllPrivateChats,
)
from telegram.ext import ExtBot  # noqa: E402

import bot as botmod  # noqa: E402
import server as servermod  # noqa: E402


BOT_TOKEN = "8967271593:AAGiJPo--K_ZK6nzR_pxgjsTQPV0R95-Tak"


def make_mock_bot():
    bot = MagicMock(spec=ExtBot)
    bot.id = 8967271593
    bot.username = "SyriaRates4Bot"
    bot.token = BOT_TOKEN
    bot.defaults = None
    bot.get_me = AsyncMock(return_value=User(
        id=8967271593,
        first_name="سعر صرف الليرة السورية",
        is_bot=True,
        username="SyriaRates4Bot",
    ))
    bot.send_message = AsyncMock()
    bot.send_photo = AsyncMock()
    bot.edit_message_text = AsyncMock()
    bot.delete_message = AsyncMock()
    bot.answer_callback_query = AsyncMock()
    bot.set_my_commands = AsyncMock()
    bot.delete_my_commands = AsyncMock()

    async def fake_get_chat_member(chat_id, user_id):
        # Simulate user 111111 not subscribed, user 222222 subscribed
        m = MagicMock()
        if user_id == 222222:
            m.status = "member"
            m.is_member = True
        else:
            m.status = "left"
            m.is_member = False
        return m

    async def fake_get_chat(chat_id):
        c = MagicMock()
        if str(chat_id) == "@SomeGroup" or str(chat_id).startswith("-10099"):
            c.type = "supergroup"
        elif str(chat_id) == "@LegacyGroup":
            c.type = "group"
        else:
            c.type = "channel"
        return c

    bot.get_chat_member = AsyncMock(side_effect=fake_get_chat_member)
    bot.get_chat = AsyncMock(side_effect=fake_get_chat)
    return bot


def make_fake_rates():
    return {
        "generated_at": "2026-12-07T00:00:00+00:00",
        "currencies": {
            "USD": {
                "code": "USD",
                "name_ar": "دولار أمريكي",
                "flag": "🇺🇸",
                "liranews": {"buy": 15000, "sell": 15100, "mid": 15050, "last_close": 15000},
                "lirascope_market": None,
                "lirascope_cbs": None,
            },
            "EUR": {
                "code": "EUR",
                "name_ar": "يورو",
                "flag": "🇪🇺",
                "liranews": {"buy": 16000, "sell": 16100, "mid": 16050, "last_close": 16000},
                "lirascope_market": None,
                "lirascope_cbs": None,
            },
            "SAR": {"code": "SAR", "name_ar": "ريال سعودي", "flag": "🇸🇦", "liranews": None, "lirascope_market": None, "lirascope_cbs": None},
            "TRY": {"code": "TRY", "name_ar": "ليرة تركية", "flag": "🇹🇷", "liranews": None, "lirascope_market": None, "lirascope_cbs": None},
            "AED": {"code": "AED", "name_ar": "درهم إماراتي", "flag": "🇦🇪", "liranews": None, "lirascope_market": None, "lirascope_cbs": None},
            "IQD": {"code": "IQD", "name_ar": "دينار عراقي", "flag": "🇮🇶", "liranews": None, "lirascope_market": None, "lirascope_cbs": None},
            "JOD": {"code": "JOD", "name_ar": "دينار أردني", "flag": "🇯🇴", "liranews": None, "lirascope_market": None, "lirascope_cbs": None},
            "LBP": {"code": "LBP", "name_ar": "ليرة لبنانية", "flag": "🇱🇧", "liranews": None, "lirascope_market": None, "lirascope_cbs": None},
        },
        "gold": {
            "G24": {"code": "G24", "name_ar": "ذهب عيار 24", "liranews": {"buy": 900000, "sell": 910000, "mid": 905000, "last_close": 900000}},
            "G21": {"code": "G21", "name_ar": "ذهب عيار 21", "liranews": {"buy": 800000, "sell": 810000, "mid": 805000, "last_close": 800000}},
            "G18": {"code": "G18", "name_ar": "ذهب عيار 18", "liranews": {"buy": 700000, "sell": 710000, "mid": 705000, "last_close": 700000}},
        },
    }


def make_fake_db(settings_doc=None, alerts=None):
    fake_db = MagicMock()
    fake_db.users.update_one = AsyncMock()
    fake_db.users.count_documents = AsyncMock(return_value=10)
    users_cursor = MagicMock()
    users_cursor.to_list = AsyncMock(return_value=[{"chat_id": 222222}, {"chat_id": -1001234567890}])
    fake_db.users.find = MagicMock(return_value=users_cursor)

    alerts_cursor = MagicMock()
    alerts_cursor.to_list = AsyncMock(return_value=alerts or [])
    fake_db.alerts.find = MagicMock(return_value=alerts_cursor)
    fake_db.alerts.update_one = AsyncMock()
    fake_db.alerts.count_documents = AsyncMock(return_value=0)

    snap_cursor = MagicMock()
    snap_cursor.sort = MagicMock(return_value=snap_cursor)
    snap_cursor.limit = MagicMock(return_value=snap_cursor)
    snap_cursor.to_list = AsyncMock(return_value=[])
    fake_db.rate_snapshots.find = MagicMock(return_value=snap_cursor)

    fake_db.settings.find_one = AsyncMock(return_value=settings_doc or {
        "_id": "settings",
        "mandatory_channels": ["@SyriaRates", "@SuperSouqFlow"],
        "broadcast_channels": ["@SyriaRates", "@SomeGroup"],
        "recommended_links": [],
        "authorized_admins": [],
        "last_broadcasted_usd": 14000,
    })
    fake_db.settings.update_one = AsyncMock()
    return fake_db


def assert_no_telegram_output(bot_mock):
    bot_mock.send_message.assert_not_awaited()
    bot_mock.send_photo.assert_not_awaited()
    bot_mock.edit_message_text.assert_not_awaited()
    bot_mock.delete_message.assert_not_awaited()
    bot_mock.answer_callback_query.assert_not_awaited()


class TestGroupSilence(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        botmod._CHAT_TYPE_CACHE.clear()
        with patch.dict("os.environ", {"TELEGRAM_TOKEN": BOT_TOKEN}):
            self.app = botmod.build_application()
        self.mock_bot = make_mock_bot()
        self._patches = [
            patch.object(ExtBot, "get_me", self.mock_bot.get_me),
            patch.object(ExtBot, "shutdown", AsyncMock()),
            patch.object(ExtBot, "send_message", self.mock_bot.send_message),
            patch.object(ExtBot, "send_photo", self.mock_bot.send_photo),
            patch.object(ExtBot, "edit_message_text", self.mock_bot.edit_message_text),
            patch.object(ExtBot, "delete_message", self.mock_bot.delete_message),
            patch.object(ExtBot, "answer_callback_query", self.mock_bot.answer_callback_query),
            patch.object(ExtBot, "get_chat_member", self.mock_bot.get_chat_member),
            patch.object(ExtBot, "get_chat", self.mock_bot.get_chat),
            patch.object(ExtBot, "set_my_commands", self.mock_bot.set_my_commands),
            patch.object(ExtBot, "delete_my_commands", self.mock_bot.delete_my_commands),
        ]
        for p in self._patches:
            p.start()
        await self.app.initialize()
        self.app.bot._bot_user = User(
            id=8967271593,
            first_name="سعر صرف الليرة السورية",
            is_bot=True,
            username="SyriaRates4Bot",
        )
        self.app.bot._initialized = True

    async def asyncTearDown(self):
        try:
            await self.app.shutdown()
        finally:
            for p in reversed(self._patches):
                p.stop()

    async def test_group_and_supergroup_incoming_updates_are_100pct_silent(self):
        fake_db = make_fake_db()
        fake_rates = make_fake_rates()

        payloads = [
            # 1. User joins group (new_chat_members)
            {
                "update_id": 1001,
                "message": {
                    "message_id": 10,
                    "date": 1700000000,
                    "chat": {"id": -1005788294034, "title": "SouqFlow", "type": "supergroup"},
                    "from": {"id": 111111, "is_bot": False, "first_name": "NewUser"},
                    "new_chat_members": [{"id": 111111, "is_bot": False, "first_name": "NewUser"}],
                },
            },
            # 2. User leaves regular group (left_chat_member)
            {
                "update_id": 1002,
                "message": {
                    "message_id": 11,
                    "date": 1700000001,
                    "chat": {"id": -555555, "title": "LegacyGroup", "type": "group"},
                    "from": {"id": 111111, "is_bot": False, "first_name": "LeavingUser"},
                    "left_chat_member": {"id": 111111, "is_bot": False, "first_name": "LeavingUser"},
                },
            },
            # 3. Unsubscribed user sends plain text in supergroup
            {
                "update_id": 1003,
                "message": {
                    "message_id": 12,
                    "date": 1700000002,
                    "chat": {"id": -1005788294034, "title": "SouqFlow", "type": "supergroup"},
                    "from": {"id": 111111, "is_bot": False, "first_name": "Chatter"},
                    "text": "مرحبا بكم في القروب",
                },
            },
            # 4. Subscribed user sends plain text in group
            {
                "update_id": 1004,
                "message": {
                    "message_id": 13,
                    "date": 1700000003,
                    "chat": {"id": -555555, "title": "LegacyGroup", "type": "group"},
                    "from": {"id": 222222, "is_bot": False, "first_name": "Member"},
                    "text": "بكم الدولار اليوم؟",
                },
            },
            # 5. Admin keyword in group
            {
                "update_id": 1005,
                "message": {
                    "message_id": 14,
                    "date": 1700000004,
                    "chat": {"id": -1005788294034, "title": "SouqFlow", "type": "supergroup"},
                    "from": {"id": 6641619062, "is_bot": False, "first_name": "Owner"},
                    "text": "صويري",
                },
            },
            # 6. Commands in group/supergroup (including @BotUsername and admin /admin)
            {
                "update_id": 1006,
                "message": {
                    "message_id": 15,
                    "date": 1700000005,
                    "chat": {"id": -1005788294034, "title": "SouqFlow", "type": "supergroup"},
                    "from": {"id": 111111, "is_bot": False, "first_name": "User"},
                    "text": "/start@SyriaRates4Bot",
                    "entities": [{"offset": 0, "length": 21, "type": "bot_command"}],
                },
            },
            {
                "update_id": 1007,
                "message": {
                    "message_id": 16,
                    "date": 1700000006,
                    "chat": {"id": -555555, "title": "LegacyGroup", "type": "group"},
                    "from": {"id": 6641619062, "is_bot": False, "first_name": "Owner"},
                    "text": "/admin",
                    "entities": [{"offset": 0, "length": 6, "type": "bot_command"}],
                },
            },
            {
                "update_id": 1008,
                "message": {
                    "message_id": 17,
                    "date": 1700000007,
                    "chat": {"id": -1005788294034, "title": "SouqFlow", "type": "supergroup"},
                    "from": {"id": 222222, "is_bot": False, "first_name": "Member"},
                    "text": "/rates",
                    "entities": [{"offset": 0, "length": 6, "type": "bot_command"}],
                },
            },
            # 7. Callback query inside a group message
            {
                "update_id": 1009,
                "callback_query": {
                    "id": "cb_group_1",
                    "from": {"id": 111111, "is_bot": False, "first_name": "User"},
                    "chat_instance": "12345",
                    "data": "m:rates",
                    "message": {
                        "message_id": 18,
                        "date": 1700000008,
                        "chat": {"id": -1005788294034, "title": "SouqFlow", "type": "supergroup"},
                        "text": "Menu",
                    },
                },
            },
            # 8. chat_member join/leave event in supergroup
            {
                "update_id": 1010,
                "chat_member": {
                    "chat": {"id": -1005788294034, "title": "SouqFlow", "type": "supergroup"},
                    "from": {"id": 111111, "is_bot": False, "first_name": "User"},
                    "date": 1700000009,
                    "old_chat_member": {"user": {"id": 111111, "is_bot": False, "first_name": "User"}, "status": "left"},
                    "new_chat_member": {"user": {"id": 111111, "is_bot": False, "first_name": "User"}, "status": "member"},
                },
            },
            # 9. my_chat_member (bot promoted to admin in group)
            {
                "update_id": 1011,
                "my_chat_member": {
                    "chat": {"id": -1005788294034, "title": "SouqFlow", "type": "supergroup"},
                    "from": {"id": 6641619062, "is_bot": False, "first_name": "Owner"},
                    "date": 1700000010,
                    "old_chat_member": {"user": {"id": 8967271593, "is_bot": True, "first_name": "Bot"}, "status": "member"},
                    "new_chat_member": {
                        "user": {"id": 8967271593, "is_bot": True, "first_name": "Bot"},
                        "status": "administrator",
                        "can_be_edited": False,
                        "is_anonymous": False,
                        "can_manage_chat": True,
                        "can_delete_messages": True,
                        "can_manage_video_chats": False,
                        "can_restrict_members": False,
                        "can_promote_members": False,
                        "can_change_info": False,
                        "can_invite_users": True,
                        "can_post_stories": False,
                        "can_edit_stories": False,
                        "can_delete_stories": False,
                    },
                },
            },
            # 10. channel_post and edited_channel_post
            {
                "update_id": 1012,
                "channel_post": {
                    "message_id": 19,
                    "date": 1700000011,
                    "chat": {"id": -1004351843199, "title": "SyriaRates", "type": "channel"},
                    "text": "تحديث جديد",
                },
            },
            {
                "update_id": 1013,
                "edited_channel_post": {
                    "message_id": 19,
                    "date": 1700000011,
                    "edit_date": 1700000012,
                    "chat": {"id": -1004351843199, "title": "SyriaRates", "type": "channel"},
                    "text": "تحديث معدل",
                },
            },
            # 11. edited_message in group
            {
                "update_id": 1014,
                "edited_message": {
                    "message_id": 20,
                    "date": 1700000012,
                    "edit_date": 1700000013,
                    "chat": {"id": -1005788294034, "title": "SouqFlow", "type": "supergroup"},
                    "from": {"id": 111111, "is_bot": False, "first_name": "User"},
                    "text": "رسالة معدلة",
                },
            },
        ]

        async def fake_get_settings():
            return await fake_db.settings.find_one({"_id": "settings"})

        with patch.object(botmod, "db", fake_db), \
             patch.object(botmod, "get_settings", fake_get_settings), \
             patch.object(botmod.rs, "get_rates", AsyncMock(return_value=fake_rates)):
            for p in payloads:
                update = Update.de_json(p, self.app.bot)
                await self.app.process_update(update)

        assert_no_telegram_output(self.mock_bot)
        fake_db.users.update_one.assert_not_awaited()

    async def test_direct_handler_calls_with_group_update_are_silent(self):
        fake_db = make_fake_db()
        ctx = MagicMock()
        ctx.bot = self.mock_bot
        ctx.user_data = {}
        ctx.args = []

        group_msg = Update.de_json({
            "update_id": 2001,
            "message": {
                "message_id": 1,
                "date": 1700000000,
                "chat": {"id": -1005788294034, "title": "SouqFlow", "type": "supergroup"},
                "from": {"id": 111111, "is_bot": False, "first_name": "User"},
                "text": "hello",
            },
        }, self.app.bot)

        group_cb = Update.de_json({
            "update_id": 2002,
            "callback_query": {
                "id": "cb_direct_1",
                "from": {"id": 111111, "is_bot": False, "first_name": "User"},
                "chat_instance": "99",
                "data": "m:verify_sub",
                "message": {
                    "message_id": 2,
                    "date": 1700000000,
                    "chat": {"id": -555555, "title": "G", "type": "group"},
                    "text": "Sub",
                },
            },
        }, self.app.bot)

        async def fake_get_settings():
            return await fake_db.settings.find_one({"_id": "settings"})

        with patch.object(botmod, "db", fake_db), \
             patch.object(botmod, "get_settings", fake_get_settings):
            self.assertFalse(await botmod.enforce_subscription(group_msg, ctx))
            await botmod.cmd_start(group_msg, ctx)
            await botmod.cmd_rates(group_msg, ctx)
            await botmod.on_text(group_msg, ctx)
            await botmod.on_callback(group_cb, ctx)

        assert_no_telegram_output(self.mock_bot)

    async def test_outbound_broadcasts_and_alerts_never_send_to_groups(self):
        alerts = [
            {"id": "a_grp", "chat_id": -1005788294034, "code": "USD", "target": 14000, "direction": "above", "active": True},
            {"id": "a_usr", "chat_id": 222222, "code": "USD", "target": 14000, "direction": "above", "active": True},
        ]
        fake_db = make_fake_db(alerts=alerts)
        fake_rates = make_fake_rates()

        async def fake_get_settings():
            return await fake_db.settings.find_one({"_id": "settings"})

        with patch.object(botmod, "db", fake_db), \
             patch.object(botmod, "get_settings", fake_get_settings), \
             patch.object(botmod.rs, "get_rates", AsyncMock(return_value=fake_rates)):
            await botmod.broadcast_rates_to_channels(self.mock_bot)
            await botmod.check_and_broadcast_rate_changes(self.mock_bot)
            await botmod.check_alerts()

        sent_chat_ids = [call.kwargs.get("chat_id", call.args[0] if call.args else None)
                         for call in self.mock_bot.send_message.await_args_list]
        self.assertIn("@SyriaRates", sent_chat_ids)
        self.assertIn(222222, sent_chat_ids)
        self.assertNotIn("@SomeGroup", sent_chat_ids)
        self.assertNotIn(-1005788294034, sent_chat_ids)

    async def test_private_chat_bot_features_still_work_normally(self):
        fake_db = make_fake_db()
        fake_rates = make_fake_rates()

        async def fake_get_settings():
            return await fake_db.settings.find_one({"_id": "settings"})

        # 1. Unsubscribed user in private DM receives mandatory sub prompt
        dm_unsub = Update.de_json({
            "update_id": 3001,
            "message": {
                "message_id": 100,
                "date": 1700000100,
                "chat": {"id": 111111, "type": "private", "first_name": "NewUser"},
                "from": {"id": 111111, "is_bot": False, "first_name": "NewUser"},
                "text": "/start",
                "entities": [{"offset": 0, "length": 6, "type": "bot_command"}],
            },
        }, self.app.bot)

        # 2. Subscribed user in private DM receives welcome menu
        dm_sub = Update.de_json({
            "update_id": 3002,
            "message": {
                "message_id": 101,
                "date": 1700000101,
                "chat": {"id": 222222, "type": "private", "first_name": "SubUser"},
                "from": {"id": 222222, "is_bot": False, "first_name": "SubUser"},
                "text": "/start",
                "entities": [{"offset": 0, "length": 6, "type": "bot_command"}],
            },
        }, self.app.bot)

        # 3. Non-admin /admin stays silent even in private DM
        dm_non_admin = Update.de_json({
            "update_id": 3003,
            "message": {
                "message_id": 102,
                "date": 1700000102,
                "chat": {"id": 222222, "type": "private", "first_name": "SubUser"},
                "from": {"id": 222222, "is_bot": False, "first_name": "SubUser"},
                "text": "/admin",
                "entities": [{"offset": 0, "length": 6, "type": "bot_command"}],
            },
        }, self.app.bot)

        with patch.object(botmod, "db", fake_db), \
             patch.object(botmod, "get_settings", fake_get_settings), \
             patch.object(botmod.rs, "get_rates", AsyncMock(return_value=fake_rates)):
            await self.app.process_update(dm_unsub)
            await self.app.process_update(dm_sub)
            count_before_non_admin = self.mock_bot.send_message.await_count
            await self.app.process_update(dm_non_admin)
            self.assertEqual(self.mock_bot.send_message.await_count, count_before_non_admin)

        calls = self.mock_bot.send_message.await_args_list
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0].kwargs["chat_id"], 111111)
        self.assertIn("الاشتراك", calls[0].kwargs["text"])
        self.assertEqual(calls[1].kwargs["chat_id"], 222222)
        self.assertIn("أسعار صرف الليرة السورية", calls[1].kwargs["text"])

    async def test_set_bot_commands_clears_group_scopes_and_sets_private_only(self):
        await botmod.set_bot_commands(self.app.bot)
        deleted_scopes = [type(c.kwargs["scope"]) for c in self.mock_bot.delete_my_commands.await_args_list]
        self.assertIn(BotCommandScopeDefault, deleted_scopes)
        self.assertIn(BotCommandScopeAllGroupChats, deleted_scopes)
        self.assertIn(BotCommandScopeAllChatAdministrators, deleted_scopes)
        self.mock_bot.set_my_commands.assert_awaited_once()
        self.assertIsInstance(self.mock_bot.set_my_commands.await_args.kwargs["scope"], BotCommandScopeAllPrivateChats)

    async def test_admin_add_bc_rejects_groups_and_accepts_channels(self):
        fake_db = make_fake_db()

        async def fake_get_settings():
            return await fake_db.settings.find_one({"_id": "settings"})

        ctx = MagicMock()
        ctx.bot = self.app.bot
        ctx.user_data = {"await": {"type": "add_bc"}}

        add_group_upd = Update.de_json({
            "update_id": 3501,
            "message": {
                "message_id": 201,
                "date": 1700000200,
                "chat": {"id": 6641619062, "type": "private", "first_name": "Owner"},
                "from": {"id": 6641619062, "is_bot": False, "first_name": "Owner"},
                "text": "@SomeGroup",
            },
        }, self.app.bot)

        with patch.object(botmod, "db", fake_db), \
             patch.object(botmod, "get_settings", fake_get_settings):
            await botmod.on_text(add_group_upd, ctx)

        fake_db.settings.update_one.assert_not_awaited()
        self.assertIn("القروبات", self.mock_bot.send_message.await_args.kwargs["text"])

        ctx.user_data = {"await": {"type": "add_bc"}}
        add_chan_upd = Update.de_json({
            "update_id": 3502,
            "message": {
                "message_id": 202,
                "date": 1700000201,
                "chat": {"id": 6641619062, "type": "private", "first_name": "Owner"},
                "from": {"id": 6641619062, "is_bot": False, "first_name": "Owner"},
                "text": "@SyriaRates",
            },
        }, self.app.bot)

        with patch.object(botmod, "db", fake_db), \
             patch.object(botmod, "get_settings", fake_get_settings):
            await botmod.on_text(add_chan_upd, ctx)

        fake_db.settings.update_one.assert_awaited_once()

    def test_webhook_endpoint_filters_group_updates_before_dispatch(self):
        fake_app = MagicMock()
        fake_app.bot = self.app.bot
        fake_app.process_update = AsyncMock()
        with patch.object(botmod, "application", fake_app):
            def _close_coro(coro):
                coro.close()
                return MagicMock()

            with patch.object(servermod.asyncio, "create_task", side_effect=_close_coro) as mock_create_task:
                client = TestClient(servermod.app)

                # Group update via /api/telegram/webhook should be ignored completely
                r1 = client.post("/api/telegram/webhook", json={
                    "update_id": 4001,
                    "message": {
                        "message_id": 1,
                        "date": 1700000000,
                        "chat": {"id": -1005788294034, "title": "SouqFlow", "type": "supergroup"},
                        "from": {"id": 111111, "is_bot": False, "first_name": "U"},
                        "new_chat_members": [{"id": 111111, "is_bot": False, "first_name": "U"}],
                    },
                })
                self.assertEqual(r1.status_code, 200)
                self.assertEqual(r1.json(), {"ok": True})
                mock_create_task.assert_not_called()

                # Legacy group left_chat_member should also be ignored completely
                r1b = client.post("/api/telegram/webhook", json={
                    "update_id": 40011,
                    "message": {
                        "message_id": 2,
                        "date": 1700000000,
                        "chat": {"id": -555555, "title": "G", "type": "group"},
                        "from": {"id": 111111, "is_bot": False, "first_name": "U"},
                        "left_chat_member": {"id": 111111, "is_bot": False, "first_name": "U"},
                    },
                })
                self.assertEqual(r1b.status_code, 200)
                self.assertEqual(r1b.json(), {"ok": True})
                mock_create_task.assert_not_called()

                # Private message via /api/telegram/webhook should be processed
                r2 = client.post("/api/telegram/webhook", json={
                    "update_id": 4002,
                    "message": {
                        "message_id": 3,
                        "date": 1700000001,
                        "chat": {"id": 222222, "type": "private", "first_name": "U"},
                        "from": {"id": 222222, "is_bot": False, "first_name": "U"},
                        "text": "/start",
                    },
                })
                self.assertEqual(r2.status_code, 200)
                self.assertEqual(r2.json(), {"ok": True})
                self.assertEqual(mock_create_task.call_count, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
