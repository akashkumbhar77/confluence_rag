from rag.answer import used_citations
from rag.access import AccessPolicy
from rag.api import _extract_page_id
from rag.chunking import PageContext, chunk_page
from rag.confluence.convert import storage_to_sections

STORAGE = """
<p>Intro paragraph&nbsp;with a <ac:link><ri:page ri:content-title="VPN Setup Guide"/></ac:link> link.</p>
<ac:structured-macro ac:name="toc"><ac:parameter ac:name="maxLevel">2</ac:parameter></ac:structured-macro>
<h2>Annual leave</h2>
<p>You get <strong>24 days</strong>.</p>
<ac:structured-macro ac:name="info"><ac:rich-text-body><p>Apply 2 weeks ahead.</p></ac:rich-text-body></ac:structured-macro>
<h3>Carry over</h3>
<ul><li>Up to 8 days<ul><li>Rest lapses</li></ul></li><li>Status <ac:structured-macro ac:name="status"><ac:parameter ac:name="title">ACTIVE</ac:parameter></ac:structured-macro></li></ul>
<h2>Commands</h2>
<ac:structured-macro ac:name="code"><ac:parameter ac:name="language">bash</ac:parameter><ac:plain-text-body><![CDATA[make dev-up && echo <ok>]]></ac:plain-text-body></ac:structured-macro>
<ac:task-list><ac:task><ac:task-status>complete</ac:task-status><ac:task-body>Install VPN</ac:task-body></ac:task></ac:task-list>
<table><tbody><tr><th>Plan</th><th>Price</th></tr><tr><td><p>Starter</p></td><td>999</td></tr></tbody></table>
"""


def test_storage_to_sections_handles_macros():
    secs = storage_to_sections(STORAGE)
    paths = [s.path for s in secs]
    assert paths == [(), ("Annual leave",), ("Annual leave", "Carry over"), ("Commands",)]
    intro = secs[0].blocks[0].text
    assert "VPN Setup Guide" in intro and "\xa0" not in intro
    leave = "\n".join(b.text for b in secs[1].blocks)
    assert "24 days" in leave and "Info: Apply 2 weeks ahead." in leave
    carry = secs[2].blocks[0].text
    assert "- Up to 8 days\n  - Rest lapses" in carry and "[ACTIVE]" in carry
    cmds = [b for b in secs[3].blocks]
    assert cmds[0].kind == "code" and "make dev-up && echo <ok>" in cmds[0].text
    assert "- [x] Install VPN" in cmds[1].text
    assert cmds[2].kind == "table" and cmds[2].header == ["Plan", "Price"] and cmds[2].rows == [["Starter", "999"]]


def _ctx():
    return PageContext("42", "Leave Policy", "People & HR", ("HR Home",))


def test_editing_one_section_changes_only_its_chunk():
    before = chunk_page(_ctx(), storage_to_sections(STORAGE), embed_model="m")
    after = chunk_page(_ctx(), storage_to_sections(STORAGE.replace("24 days", "26 days")), embed_model="m")
    assert [c.chunk_id for c in before] == [c.chunk_id for c in after]
    changed = [a.chunk_id for b, a in zip(before, after) if a.content_hash != b.content_hash]
    assert changed == [before[1].chunk_id]
    assert before[1].search_text.startswith("Page: Leave Policy\nSpace: People & HR\nLocation: HR Home\nSection: Annual leave")


def test_model_change_changes_every_hash():
    a = chunk_page(_ctx(), storage_to_sections(STORAGE), embed_model="m1")
    b = chunk_page(_ctx(), storage_to_sections(STORAGE), embed_model="m2")
    assert all(x.content_hash != y.content_hash for x, y in zip(a, b))


def test_big_table_splits_with_header_repeated():
    rows = "".join(f"<tr><td>Item {i}</td><td>{'x' * 80}</td></tr>" for i in range(60))
    storage = f"<h2>Prices</h2><table><tr><th>Item</th><th>Detail</th></tr>{rows}</table>"
    chunks = chunk_page(_ctx(), storage_to_sections(storage), target_chars=800, max_chars=1200, embed_model="m")
    assert len(chunks) > 3
    assert all(c.content.startswith("| Item | Detail |") for c in chunks)
    assert all(len(c.content) <= 1200 for c in chunks)
    assert len({c.chunk_id for c in chunks}) == len(chunks)


def test_duplicate_headings_get_unique_ids():
    storage = "<h2>Notes</h2><p>a</p><h2>Notes</h2><p>b</p>"
    ids = [c.chunk_id for c in chunk_page(_ctx(), storage_to_sections(storage), embed_model="m")]
    assert len(ids) == len(set(ids)) == 2


def test_used_citations():
    assert used_citations("A [2]. B [1, 3]. C [9] [2]", 3) == [2, 1, 3]


def test_access_policy():
    p = AccessPolicy(["HR", "ENG", "IT"], {"default": ["HR"], "users": {"u1": ["*"]},
                                            "groups": {"eng": ["ENG", "NOPE"]}})
    assert p.spaces_for(None) == ["HR"]
    assert p.spaces_for("u1") == ["ENG", "HR", "IT"]
    assert p.spaces_for("u2", ["eng"]) == ["ENG", "HR"]
    assert AccessPolicy(["HR"], None).spaces_for("anyone") == ["HR"]


def test_extract_page_id_shapes():
    assert _extract_page_id({"page": {"id": 123}}) == "123"
    assert _extract_page_id({"content": {"id": "9", "type": "page"}}) == "9"
    assert _extract_page_id({"content": {"id": "9", "type": "blogpost"}}) is None
    assert _extract_page_id({"pageId": "7"}) == "7"
    assert _extract_page_id({"foo": 1}) is None


def test_not_found_marker_means_not_found():
    from rag.answer import Answerer
    from rag.retrieval import Hit, RetrievalResult

    class R:
        def search(self, q, spaces):
            return RetrievalResult([Hit("c", "p", "VPN Setup Guide", "IT", "IT Help", "", "", "x", None, [], 1, 0.9, 1)], 0.9, 1)

    class L:
        def __init__(self, text): self.text = text
        def complete(self, system, user): return self.text

    a = Answerer(R(), L("NOT_FOUND: The Wi-Fi password isn't documented; ask #it-help [1].")).ask("wifi?", ["IT"])
    assert a.found is False and a.answer.startswith("I couldn't find this") and "#it-help" in a.answer
    b = Answerer(R(), L("We use Tailscale [1].")).ask("vpn?", ["IT"])
    assert b.found is True and b.citations[0].title == "VPN Setup Guide"


def test_cite_by_page_merges_sections_of_one_page():
    from rag.answer import Answerer, cite_by_page
    from rag.retrieval import Hit, RetrievalResult

    def hit(page, title, section):
        return Hit(f"{page}-{section}", page, title, "IT", "IT Help", f"https://x/{page}", section,
                   "x", None, [], 1, 0.9, 1)

    hits = [hit("p1", "Laptop", "Intro"), hit("p2", "VPN", "Install"), hit("p2", "VPN", "Approval"),
            hit("p2", "VPN", "When")]
    text, mapping = cite_by_page("Use Tailscale [2]. Wait a day [3][4]. Get a laptop [1, 3]. Bad [9].", hits)
    assert text == "Use Tailscale [1]. Wait a day [1]. Get a laptop [2, 1]. Bad."
    assert mapping == {2: 1, 3: 1, 4: 1, 1: 2}

    class R:
        def search(self, q, spaces): return RetrievalResult(hits, 0.9, 1)

    class L:
        def complete(self, system, user): return "Install it [2]. Approval [3][4]."

    a = Answerer(R(), L()).ask("vpn?", ["IT"])
    assert a.answer == "Install it [1]. Approval [1]."
    assert [(c.n, c.title, c.section) for c in a.citations] == [(1, "VPN", "Install; Approval; When")]


def test_formulas_are_computed_safely():
    from rag.answer import compute_formulas as f

    assert f("Cost ₹{{2999 * 10 * 1.18}} a year [1].") == "Cost ₹35,388.20 a year [1]."
    assert f("{{₹2,999 × 10 + 18%}}") == "29,990.18"
    assert [f("{{%s}}" % x) for x in ("999", "1000", "1234567", "-100000", "0.1 + 0.2")] == [
        "999", "1,000", "12,34,567", "-1,00,000", "0.30"]
    for bad in ("1/0", "__import__('os')", "9**9", "price * 2", ""):
        assert f("{{%s}}" % bad) == bad
