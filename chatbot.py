import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

KNOWLEDGE_PATH = Path(__file__).parent / "knowledge.json"
GROQ_MODEL = "openai/gpt-oss-20b"

_client = None


def load_knowledge():
    with open(KNOWLEDGE_PATH, encoding="utf-8") as f:
        return json.load(f)


KNOWLEDGE = load_knowledge()


def is_young(age):
    return age <= 7


def pick_text(item, age, name):
    key = "young" if is_young(age) else "older"
    return item[key].format(name=name)


def has_urgent_words(text):
    lowered = text.lower()
    return any(word in lowered for word in KNOWLEDGE["urgent_keywords"])


def urgent_reply(age, name):
    if is_young(age):
        return (
            f"{name}, this sounds important. Please tell a grown-up right now. "
            "I only give small tips. I am not a doctor."
        )
    return (
        f"{name}, this may need a parent or doctor right away. "
        "Please tell a grown-up now. I only share education and tips, not medical treatment."
    )


def keyword_in_text(keyword, text):
    if " " in keyword or len(keyword) >= 4:
        return keyword in text
    return re.search(r"\b" + re.escape(keyword) + r"\b", text) is not None


def match_simple(group, text):
    lowered = text.lower()
    return any(keyword_in_text(word, lowered) for word in group["keywords"])


def match_topic(user_text):
    best = None
    best_score = 0
    lowered = user_text.lower()
    for topic in KNOWLEDGE["topics"]:
        score = sum(
            len(word)
            for word in topic["keywords"]
            if keyword_in_text(word, lowered)
        )
        if score > best_score:
            best_score = score
            best = topic
    return best


def groq_client():
    global _client
    if _client is not None:
        return _client

    api_key = os.getenv("GROQ_API_KEY") or os.getenv("groq_api_key")
    if not api_key:
        return None

    _client = Groq(api_key=api_key)
    return _client


def system_prompt(name, age, topic):
    level = "very simple short sentences" if is_young(age) else "clear and friendly sentences"
    tip = ""
    if topic:
        tip = (
            "\nA local tip that may help:\n"
            f"- Younger kids: {topic['young']}\n"
            f"- Older kids: {topic['older']}\n"
        )

    topics = ", ".join(item["id"].replace("_", " ") for item in KNOWLEDGE["topics"])
    return (
        "You are Sushruta Bot, a friendly health helper for children.\n"
        f"The child's name is {name}. Age: {age}. Use {level}.\n"
        "You only give health education, home-care tips, first-aid steps, and healthy habits.\n"
        "Never diagnose. Never name medicines or doses. Never pretend to be a real doctor.\n"
        "If something sounds serious, tell them to get a parent or grown-up immediately.\n"
        "Keep answers short: about 4 to 8 sentences. Use a warm, calm tone.\n"
        f"You can talk about: {topics}.\n"
        f"{tip}"
        "End serious or symptom answers by reminding them to tell a grown-up if they feel worse."
    )


def history_to_messages(history):
    messages = []
    for row in (history or [])[-8:]:
        role = "user" if row["role"] == "child" else "assistant"
        messages.append({"role": role, "content": row["message"]})
    return messages


def llm_reply(user_text, name, age, history, topic):
    client = groq_client()
    if client is None:
        return None

    messages = [{"role": "system", "content": system_prompt(name, age, topic)}]
    messages.extend(history_to_messages(history))
    messages.append({"role": "user", "content": user_text})

    result = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=messages,
        temperature=0.4,
        max_tokens=250,
    )
    text = result.choices[0].message.content
    return text.strip() if text else None


def keyword_reply(user_text, name, age, topic):
    text = user_text.strip()

    if match_simple(KNOWLEDGE["greetings"], text) and len(text.split()) <= 4:
        return pick_text(KNOWLEDGE["greetings"], age, name)

    if match_simple(KNOWLEDGE["thanks"], text):
        return pick_text(KNOWLEDGE["thanks"], age, name)

    if match_simple(KNOWLEDGE["bye"], text) and len(text.split()) <= 4:
        return pick_text(KNOWLEDGE["bye"], age, name)

    if topic:
        return pick_text(topic, age, name)

    return pick_text(KNOWLEDGE["fallback"], age, name)


def get_reply(user_text, name, age, history=None):
    """Return (reply_text, matched_topic_or_none)."""
    text = user_text.strip()
    if not text:
        if is_young(age):
            return f"Please type a message, {name}.", None
        return f"Please type a question, {name}.", None

    if has_urgent_words(text):
        return urgent_reply(age, name), None

    topic = match_topic(text)

    try:
        reply = llm_reply(text, name, age, history, topic)
        if reply:
            return reply, topic
    except Exception:
        pass

    return keyword_reply(text, name, age, topic), topic
