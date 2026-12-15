from rag.access import AccessPolicy
from rag.slack_bot import (API_DOWN, NOT_A_QUESTION, THINKING, Identity, answer_blocks, answer_in_slack,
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

    def ask(q, uid):
        asked.append((q, uid))
        return ANSWER

    ident = Identity(slack)
    for _ in range(2):
        answer_in_slack(slack, ask, ident, channel="C1", thread_ts="9.9", slack_user="U1",
                        text="<@UBOT> leave days?")
    assert asked[0] == ("leave days?", "akash@example.com")  # lower-cased email
    assert slack.lookups == 1  # cached
    assert slack.posts[0] == {"channel": "C1", "thread_ts": "9.9", "text": THINKING}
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
