"""Template-based drafting plus deterministic structural QA (the real system adds many more checks)."""
TEMPLATE = (
    "Hello {contact_name},\n\n"
    "I am writing about a possible guest conversation on {outlet}. {topic_hook}\n\n"
    "My book, In the Shadow of Goliath, is the reason for the note, but the conversation I am proposing "
    "is about the question above. I can send a short outline if that would help.\n\n"
    "Thank you for considering it.\n\nSample Author (demo)"
)
EM_DASH = "—"
WORD_LIMIT = 340


def render(c):
    return {"id": c["id"], "to": c["email"], "subject": f"Guest idea for {c['outlet']}",
            "body": TEMPLATE.format(contact_name=c["contact_name"], outlet=c["outlet"], topic_hook=c["topic_hook"])}


def lint(d):
    problems = []
    if EM_DASH in d["body"] or EM_DASH in d["subject"]:
        problems.append("em_dash_banned")
    if len(d["body"].split()) > WORD_LIMIT:
        problems.append("over_word_limit")
    return problems
