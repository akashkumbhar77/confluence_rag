"""Follow-up questions: completed from the conversation, then answered like any other question."""
from rag.answer import FOLLOW_UP_PROMPT, Answerer
from rag.retrieval import Hit, RetrievalResult

TURNS = [{"role": "user", "text": "Minimum Android version?"}, {"role": "assistant", "text": "Android 8.0 [1]."}]


class Search:
    def __init__(self):
        self.calls = []

    def search(self, q, spaces):
        self.calls.append((q, spaces))
        return RetrievalResult([Hit("c", "p", "Devices", "ENG", "Eng", "", "", "x", None, [], 1, 0.9, 1)], 0.9, 1)


class Model:
    def __init__(self, rewrite):
        self.rewrite, self.systems, self.last = rewrite, [], ""

    def complete(self, system, user):
        self.systems.append(system)
        if system == FOLLOW_UP_PROMPT:
            if isinstance(self.rewrite, Exception):
                raise self.rewrite
            return self.rewrite
        self.last = user
        return "iOS 16 [1]."


def run(rewrite, question="and for iOS?", history=TURNS):
    s, m = Search(), Model(rewrite)
    return Answerer(s, m).ask(question, ["IT"], history=history), s, m


def test_follow_up_is_searched_and_answered_in_full():
    a, s, m = run("What is the minimum iOS version?")
    assert s.calls == [("What is the minimum iOS version?", ["IT"])]
    assert m.last.endswith("Question: What is the minimum iOS version?") and "Android 8.0" not in m.last
    assert a.question == "and for iOS?" and a.asked_as == "What is the minimum iOS version?"


def test_unchanged_question_is_not_reported():
    assert run("and for ios")[0].asked_as is None


def test_no_history_means_no_extra_model_call():
    for h in (None, []):
        _, s, m = run("never used", history=h)
        assert FOLLOW_UP_PROMPT not in m.systems and s.calls[0][0] == "and for iOS?"


def test_bad_rewrites_fall_back_to_the_question():
    for bad in ("", "x" * 600, RuntimeError("down")):
        a, s, _ = run(bad)
        assert s.calls[0][0] == "and for iOS?" and a.found and a.asked_as is None
