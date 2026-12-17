from rag.access import AccessPolicy
from rag.slack_bot import (API_DOWN, CHANNEL_HINT, NOT_A_QUESTION, THINKING, Identity, answer_blocks, answer_in_slack,
                           clean_question, to_mrkdwn)


class FakeSlack:
    def __init__(self, email="Akash@Example.com", fail_lookup=False):
        self.posts, self.updates, self.lookups = [], [], 0
        self.email, self.fail_lookup = email, fail_lookup

    def chat_postMessage(self, **kw):
        self.posts.append(kw)
        return {"ts": "111.222"}

    def chat_update(self, **kw):
        self.updates.append(kw)

    def users_info(self, user):
        self.lookups += 1
        if self.fail_lookup:
            raise RuntimeError("missing_scope")
        return {"user": {"profile": {"email": self.email}}}


ANSWER = {
    "answer": "You get **24 days** [1].\n\n*   Accrues 2 days/month [1].\n- Carry over up to 8 [1].",
    "found": True,
    "citations": [{"n": 1, "title": "Leave Policy", "url": "https://x/wiki/leave", "space": "People & HR",
                   "section": "", "last_modified": "2026-12-14T14:47:39+05:30"}],
}


def test_clean_question_and_mrkdwn():
    assert clean_question("<@U123ABC>  how many leave days? ") == "how many leave days?"
    out = to_mrkdwn("## Steps\n*   **Install** [Tailscale](https://tailscale.com)\n  - nested")
    assert out == "*Steps*\n• *Install* <https://tailscale.com|Tailscale>\n    • nested"


def test_answer_blocks_sources_and_related_label():
    text, blocks = answer_blocks(ANSWER)
    assert "*24 days*" in text and "• Accrues" in text
    assert blocks[1]["elements"][0]["text"] == \
        "[1] <https://x/wiki/leave|Leave Policy> · People & HR · updated 2026-12-14"
    _, blocks = answer_blocks({**ANSWER, "found": False})
    assert blocks[1]["elements"][0]["text"].startswith("Related: [1] <https://x/wiki/leave|Leave Policy>")
    _, blocks = answer_blocks({**ANSWER, "found": False, "citations": []})
    assert len(blocks) == 1


def test_long_answer_is_truncated():
    text, _ = answer_blocks({"answer": "line\n" * 2000, "found": False})
    assert len(text) <= 3000 and text.endswith("…")


def test_answer_in_slack_posts_placeholder_then_answer_with_email_identity():
    slack, asked = FakeSlack(), []

    def ask(q, uid, history):
        asked.append((q, uid))
        return ANSWER

    ident = Identity(slack)
    for _ in range(2):
        answer_in_slack(slack, ask, ident, channel="D1", thread_ts="9.9", slack_user="U1",
                        text="<@UBOT> leave days?", private=True)
    assert asked[0] == ("leave days?", "akash@example.com")  # lower-cased email
    assert slack.lookups == 1  # cached
    assert slack.posts[0] == {"channel": "D1", "thread_ts": "9.9", "text": THINKING}
    assert slack.updates[0]["ts"] == "111.222" and "*24 days*" in slack.updates[0]["text"]


def test_identity_falls_back_to_slack_id():
    assert Identity(FakeSlack(fail_lookup=True)).user_id("U777") == "U777"
    assert Identity(FakeSlack(email=None)).user_id("U778") == "U778"


def test_api_failure_and_empty_question():
    slack = FakeSlack()

    def boom(q, uid):
        raise ConnectionError("api down")

    answer_in_slack(slack, boom, Identity(slack), channel="D1", thread_ts=None, slack_user="U1", text="hi there")
    assert slack.updates[-1]["text"] == API_DOWN
    answer_in_slack(slack, boom, Identity(slack), channel="D1", thread_ts=None, slack_user="U1", text="<@UBOT>")
    assert slack.posts[-1]["text"] == NOT_A_QUESTION


def test_policy_matches_emails_case_insensitively():
    p = AccessPolicy(["HR", "ENG"], {"default": ["HR"], "users": {"Akash@Example.com": ["*"]}})
    assert p.spaces_for("akash@example.com") == ["ENG", "HR"]
    assert p.spaces_for("someone@else.com") == ["HR"]


def test_channel_answers_never_use_personal_access(monkeypatch):
    """Drive the real event handlers: a mention asks without an identity, a DM asks as the person."""
    import slack_bolt

    from rag.config import Settings
    from rag.slack_bot import build_app

    handlers = {}

    class App:
        def __init__(self, token):
            self.client = FakeSlack()

        def event(self, name):
            return lambda fn: handlers.setdefault(name, fn)

    class Rag:
        asked = []

        def ask(self, q, uid, history=None):
            self.asked.append(uid)
            return {"answer": "I couldn't find this.", "found": False, "citations": []}

    monkeypatch.setattr(slack_bolt, "App", App)
    app = build_app(Settings(slack_bot_token="x"), Rag())
    hints = lambda: CHANNEL_HINT in str(app.client.updates[-1]["blocks"])

    handlers["app_mention"]({"channel": "C1", "ts": "1.1", "user": "U1", "text": "<@UBOT> kafka?"}, app.client)
    assert Rag.asked == [None] and app.client.lookups == 0 and hints()
    handlers["message"]({"channel": "D1", "channel_type": "im", "ts": "2.2", "user": "U1", "text": "kafka?"}, app.client)
    assert Rag.asked == [None, "akash@example.com"] and not hints()
    handlers["message"]({"channel": "C1", "channel_type": "channel", "ts": "3.3", "user": "U1", "text": "kafka?"}, app.client)
    assert len(Rag.asked) == 2


def test_channel_hint_only_when_nothing_was_found():
    slack = FakeSlack()
    answer_in_slack(slack, lambda q, uid: ANSWER, Identity(slack), channel="C1", thread_ts="1", slack_user="U1", text="leave?")
    assert CHANNEL_HINT not in str(slack.updates[-1])


class Chat(FakeSlack):
    def __init__(self, messages=(), fail=False):
        super().__init__()
        self.messages, self.fail, self.reads = list(messages), fail, []

    def _read(self, kind, kw):
        self.reads.append((kind, kw))
        if self.fail:
            raise RuntimeError("missing_scope")
        return {"messages": self.messages}

    def conversations_history(self, **kw):
        return self._read("history", kw)

    def conversations_replies(self, **kw):
        return self._read("replies", kw)


CHAT = [  # newest first, as Slack returns a DM
    {"ts": "1000.5", "user": "U1", "text": "and for iOS?"},
    {"ts": "1000.4", "bot_id": "B1", "text": THINKING},
    {"ts": "1000.3", "user": "U1", "text": "x", "subtype": "message_deleted"},
    {"ts": "1000.2", "bot_id": "B1", "text": "Android 8.0 [1]."},
    {"ts": "1000.1", "user": "U1", "text": "Minimum Android version?"},
]
TURNS = [{"role": "user", "text": "Minimum Android version?"}, {"role": "assistant", "text": "Android 8.0 [1]."}]


def _ask_in(chat, **kw):
    seen = []

    def ask(q, uid, history=None):
        seen.append(history)
        return {**ANSWER, "asked_as": "Minimum <iOS> version?"}

    answer_in_slack(chat, ask, Identity(chat), channel="X1", slack_user="U1", text="and for iOS?", ts="1000.5", **kw)
    return seen[0]


def test_dm_follow_up_sends_the_conversation_and_shows_how_it_was_understood():
    chat = Chat(CHAT)
    assert _ask_in(chat, thread_ts=None, private=True) == TURNS
    assert chat.reads[0][0] == "history" and chat.reads[0][1]["oldest"] == "-799.500000"
    assert "Understood as: Minimum iOS version?" in str(chat.updates[-1]["blocks"])
    chat = Chat(CHAT)
    assert _ask_in(chat, thread_ts="1000.1", private=True) == TURNS and chat.reads[0][0] == "replies"


def test_channels_never_read_history_and_a_failed_read_still_answers():
    chat = Chat(CHAT)
    assert _ask_in(chat, thread_ts="1000.1") is None and chat.reads == []
    chat = Chat(fail=True)
    assert _ask_in(chat, thread_ts=None, private=True) == [] and "24 days" in chat.updates[-1]["text"]
