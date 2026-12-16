"""Second search when the first one doesn't answer the question."""
from rag.answer import REWRITE_PROMPT, Answerer
from rag.retrieval import Hit, RetrievalResult

Q = "What message queue do we use?"


def hit(cid, title="Architecture"):
    return Hit(cid, f"page-{cid}", title, "ENG", "Engineering", "", "", "x", None, [], 1, 0.9, 1)


class Search:
    """Returns the given hit lists in order and records (query, spaces)."""

    def __init__(self, *results):
        self.results, self.calls = list(results), []

    def search(self, q, spaces):
        self.calls.append((q, list(spaces)))
        return RetrievalResult(self.results.pop(0), 0.9, 1)


class Model:
    def __init__(self, *answers, rewrite="Kafka event streaming"):
        self.answers, self.rewrite, self.prompts = list(answers), rewrite, []

    def complete(self, system, user):
        if system == REWRITE_PROMPT:
            if isinstance(self.rewrite, Exception):
                raise self.rewrite
            return self.rewrite
        self.prompts.append(user)
        return self.answers.pop(0)


def ask(search, model, spaces=("ENG",), **kw):
    return Answerer(search, model, retry_not_found=True, **kw).ask(Q, list(spaces))


def test_retry_answers_original_question_in_the_same_spaces():
    s, m = Search([hit("a")], [hit("b", "Kafka Topics")]), Model("NOT_FOUND: no queue.", "We use Kafka [1].")
    a = ask(s, m, ["ENG", "HR"])
    assert a.found and a.answer == "We use Kafka [1]." and a.citations[0].title == "Kafka Topics"
    assert a.retry_query == "Kafka event streaming"
    assert s.calls == [(Q, ["ENG", "HR"]), ("Kafka event streaming", ["ENG", "HR"])]
    assert m.prompts[1].endswith(f"Question: {Q}")


def test_retry_when_first_search_returns_no_hits():
    assert ask(Search([], [hit("b")]), Model("We use Kafka [1].")).found


def test_no_retry_when_first_answer_is_found_or_retry_is_off():
    s = Search([hit("a")])
    assert ask(s, Model("We use Kafka [1].")).retry_query is None and len(s.calls) == 1
    s = Search([hit("a")])
    assert not Answerer(s, Model("NOT_FOUND")).ask(Q, ["ENG"]).found and len(s.calls) == 1


def test_no_retry_without_any_allowed_space():
    s = Search([])
    assert not ask(s, Model(), []).found and len(s.calls) == 1


def test_first_result_is_kept_when_retry_does_not_help():
    first = "NOT_FOUND: ask #platform [1]."
    for search, model in [
        (Search([hit("a")], [hit("b")]), Model(first, "NOT_FOUND: still nothing.")),
        (Search([hit("a")], [hit("b")]), Model(first, "Probably RabbitMQ.")),  # uncited: not trusted
        (Search([hit("a")], [hit("a")]), Model(first)),  # nothing new, no second answer call
        (Search([hit("a")]), Model(first, rewrite=Q)),
        (Search([hit("a")]), Model(first, rewrite="")),
        (Search([hit("a")]), Model(first, rewrite=RuntimeError("model down"))),
    ]:
        a = ask(search, model)
        assert not a.found and "sk #platform" in a.answer and a.retry_query is None
        assert not search.results and not model.answers
