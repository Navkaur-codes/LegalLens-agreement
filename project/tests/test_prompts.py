from app.prompts import (
    CHAT_SYSTEM_PROMPT,
    FACTS_SYSTEM_PROMPT,
    SYSTEM_PROMPT,
    build_facts_messages,
    build_messages,
    build_repair_message,
    format_document,
)


def test_document_is_delimited_with_page_numbers():
    text = format_document(["first page", "second page"])

    assert text.startswith("<document>") and text.endswith("</document>")
    assert '<page n="1">\nfirst page\n</page>' in text
    assert '<page n="2">\nsecond page\n</page>' in text


def test_messages_put_rules_in_system_and_document_in_user():
    system, user = build_messages(["page text"])

    assert system["role"] == "system" and system["content"] == SYSTEM_PROMPT
    assert user["role"] == "user" and '<page n="1">' in user["content"]


def test_system_prompt_encodes_legal_boundaries_and_injection_defence():
    for rule in ("Never give legal advice", "untrusted data", "VERBATIM quote", "action_plan", "missing_or_unclear"):
        assert rule in SYSTEM_PROMPT


def test_repair_message_truncates_long_errors():
    message = build_repair_message("x" * 10_000)
    assert message["role"] == "user"
    assert len(message["content"]) < 2_000


def test_brief_prompt_covers_internship_and_campus_placement_offers():
    for text in ("internship offer", "campus placement", '"offer_kind"', "stipend", "backlogs"):
        assert text in SYSTEM_PROMPT


def test_facts_prompt_forbids_calculation_and_requires_amounts_in_quotes():
    system, user = build_facts_messages(["page text"])
    assert system["content"] == FACTS_SYSTEM_PROMPT
    assert '<page n="1">' in user["content"]
    for rule in ("never calculate", "CONTAINS the value or amount", "Do not add, convert or total", "untrusted data"):
        assert rule in FACTS_SYSTEM_PROMPT


def test_chat_prompt_keeps_legal_boundaries():
    for rule in ("ONLY from the document excerpts", "Never give legal advice", "VERBATIM quote", "untrusted data"):
        assert rule in CHAT_SYSTEM_PROMPT


def test_chat_prompt_reports_duties_as_stated_in_the_document():
    assert "The document states that" in CHAT_SYSTEM_PROMPT
    assert 'Never tell the user what they "must"' in CHAT_SYSTEM_PROMPT
