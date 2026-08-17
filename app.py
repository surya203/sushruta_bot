import streamlit as st

from chatbot import get_reply
from database import (
    get_chat,
    get_latest_profile,
    get_symptom_notes,
    init_db,
    save_chat,
    save_profile,
    save_symptom_note,
)

st.set_page_config(page_title="Sushruta Bot", page_icon="🩺", layout="centered")
init_db()

st.markdown(
    """
    <style>
    .stApp {
        background: #212121;
        color: #ececec;
    }
    [data-testid="stHeader"] {
        background: #212121;
    }
    [data-testid="stSidebar"] {
        background: #171717;
        border-right: 1px solid #2f2f2f;
    }
    [data-testid="stSidebar"] * {
        color: #ececec;
    }
    h1, h2, h3, p, label, span, .stMarkdown, .stCaption {
        color: #ececec !important;
    }
    .stButton > button {
        background: #10a37f;
        color: #ffffff;
        border: none;
        border-radius: 8px;
        font-weight: 600;
    }
    .stButton > button:hover {
        background: #0e8c6d;
        color: #ffffff;
    }
    [data-testid="stChatMessage"] {
        background: transparent;
        color: #ececec;
    }
    [data-testid="stChatInput"] {
        background: #2f2f2f;
        border: 1px solid #444444;
        border-radius: 24px;
        color: #ececec;
    }
    [data-testid="stBottomBlockContainer"] {
        background: #212121;
    }
    [data-testid="stAlert"] {
        background: #2f2f2f;
        color: #ececec;
        border: 1px solid #3f3f3f;
    }
    .stTextInput input, .stSlider {
        color: #ececec;
    }
    div[data-baseweb="input"] > div {
        background: #2f2f2f;
        border-color: #3f3f3f;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "child_id" not in st.session_state:
    latest = get_latest_profile()
    if latest:
        st.session_state.child_id = latest["id"]
        st.session_state.name = latest["name"]
        st.session_state.age = latest["age"]
        st.session_state.parent_contact = latest["parent_contact"] or ""
    else:
        st.session_state.child_id = None
        st.session_state.name = ""
        st.session_state.age = 8
        st.session_state.parent_contact = ""

st.title("Sushruta Bot")
st.caption("A friendly health helper for kids aged 3 to 13. Tips only — not a doctor.")

with st.sidebar:
    st.header("Your profile")
    name = st.text_input("Your name", value=st.session_state.name)
    age = st.slider("Your age", min_value=3, max_value=13, value=int(st.session_state.age))
    parent_contact = st.text_input(
        "Parent phone or email",
        value=st.session_state.parent_contact,
        help="A grown-up's contact, saved on this computer only.",
    )

    if st.button("Save profile", type="primary"):
        if not name.strip():
            st.warning("Please type your name.")
        else:
            child_id = save_profile(name, age, parent_contact)
            st.session_state.child_id = child_id
            st.session_state.name = name.strip()
            st.session_state.age = age
            st.session_state.parent_contact = parent_contact.strip()
            st.success(f"Hi {name.strip()}! You can chat now.")

    if st.session_state.child_id:
        st.divider()
        st.subheader("Symptom notes")
        notes = get_symptom_notes(st.session_state.child_id)
        if not notes:
            st.write("None yet.")
        else:
            for note in notes[:8]:
                st.write(f"- **{note['symptom']}** ({note['time']})")

st.info(
    "I share simple health education and first-aid tips. "
    "I do not diagnose illness or give medicine. "
    "If you feel very sick, tell a parent or guardian."
)

if not st.session_state.child_id:
    st.write("Fill your name and age in the left sidebar, then tap **Save profile** to start chatting.")
else:
    child_name = st.session_state.name
    child_age = st.session_state.age
    child_id = st.session_state.child_id

    history = get_chat(child_id)
    if not history:
        hello, _ = get_reply("hello", child_name, child_age)
        save_chat(child_id, "bot", hello)
        history = get_chat(child_id)

    for row in history:
        ui_role = "user" if row["role"] == "child" else "assistant"
        avatar = "🧒" if row["role"] == "child" else "🩺"
        with st.chat_message(ui_role, avatar=avatar):
            st.write(row["message"])

    prompt = st.chat_input("Ask me about coughs, first aid, or healthy habits...")
    if prompt:
        past = history
        save_chat(child_id, "child", prompt)
        with st.chat_message("user", avatar="🧒"):
            st.write(prompt)

        with st.spinner("Thinking..."):
            reply, topic = get_reply(prompt, child_name, child_age, history=past)

        if topic and topic.get("category") == "symptom":
            save_symptom_note(child_id, topic["id"], prompt)

        save_chat(child_id, "bot", reply)
        with st.chat_message("assistant", avatar="🩺"):
            st.write(reply)
