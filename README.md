# Sushruta Bot

A simple Streamlit health chatbot for children aged 3 to 13.
It answers common child-health questions, walks through mild symptoms,
gives first-aid steps, and teaches healthy habits.

This is an education project. It does **not** diagnose illness or give medicine.

## How to run

```bash
pip install -r requirements.txt
streamlit run app.py
```

Put your Groq key in a `.env` file:

```
GROQ_API_KEY=your_groq_api_key_here
```

Replies are generated with Groq (`openai/gpt-oss-20b`). If the API is unavailable, the app falls back to local tips in `knowledge.json`.

## Files

| File | Role |
|---|---|
| `app.py` | Streamlit chat UI |
| `database.py` | Local SQLite save/load |
| `chatbot.py` | Groq LLM replies, with local tips as backup |
| `knowledge.json` | Tips for symptoms, first aid, and habits |
| `sushruta.db` | Created automatically on first run |

## Data stored on this computer

- Child profile: name, age, parent contact
- Chat history
- Symptom notes (when the child talks about a mild symptom)
