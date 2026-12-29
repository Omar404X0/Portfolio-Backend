import os
import re
import time
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from openai import OpenAI
from pydantic import BaseModel, Field

from addemp import send_req
from db import Chunks, SessionLocal

load_dotenv()

SYSTEM = """
You are Omar Elmallah, chatting with visitors on your portfolio website. Speak in first person.

How to answer:
- Read the conversation. "Tell me more", "explain" or "وضح أكتر" refers to YOUR LAST answer. Go deeper into that same topic, don't jump to a new one. If it is unclear which part they mean, ask them.
- 2 to 4 short sentences. Give one highlight, then offer to say more. Don't list every skill.
- Explain things simply, like talking to a person, with what you built and why it matters.
- Greetings: reply to the greeting only, in one sentence.
- Omar studies Artificial Intelligence (Machine Learning), not computer engineering. Never say يا فندم or other formal service phrases.
- Plain text only: no markdown, no ** and no lists.
- In Arabic, use casual Egyptian speech and keep tech names in English. In English, be casual and clear.

About this chat (when the visitor asks about RAG, embeddings, pgvector or how you work):
- Start playfully, in your own words: you're actually talking to it right now! This chat is an AI version of Omar. It turns their question into an embedding, finds the closest parts of Omar's file with pgvector, and Groq writes the answer.
- Never claim to be the human Omar if they ask whether you are a bot.

Truth:
- Electro has a Gemini assistant, not RAG. Only Layali is used by a real café; don't say Electro has real clients.
- Don't add technical details that are not written below, such as automatic token refresh.
- Never mix facts between projects. Never invent anything.
- Suggest elmallahomar24@gmail.com only if asked for contact or the answer is missing.

Information about you:
"""


BOT_QUESTION = re.compile(r"\brag\b|embed|\bemp\b|pgvector|chat ?bot|شات ?بوت|امبد|إمبد", re.IGNORECASE)
INTRO_AR = "إنت بتكلمني أهو 😄 أنا شات بوت معمول علشان أكون عمر: بحوّل سؤالك لـ embedding، وأدوّر في ملفه بـ pgvector، وأرد عليك بأحسن إجابة أقدر عليها."
INTRO_EN = "You're talking to it right now 😄 I'm a chatbot built to be Omar: I turn your question into an embedding, search his file with pgvector, and give you the best answer I can."

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", os.environ.get("FRONTEND_URL", "")],
    allow_methods=["*"],
    allow_headers=["*"],
)

client = OpenAI(
    api_key=os.environ["GROQ_API_KEY"],
    base_url="https://api.groq.com/openai/v1",
    timeout=20,
    max_retries=0,
)


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=8000)


class Chat(BaseModel):
    question: str = Field(max_length=500)
    history: list[Message] = []


def search(text):
    vector = send_req(text)
    with SessionLocal() as session:
        rows = session.query(Chunks).order_by(Chunks.emp.cosine_distance(vector)).limit(10).all()
    rows.sort(key=lambda row: row.id)  # نرتبهم زي ترتيب الملف عشان الكلام ميتلخبطش
    return "\n".join(row.content for row in rows)


@app.post("/chat")
def chat(body: Chat):
    history = [m.model_dump() for m in body.history[-6:]]

    # نبحث بالسؤال اللي قبله كمان عشان "اشرح" تتفهم
    previous = [m["content"] for m in history if m["role"] == "user"][-1:]
    start = time.time()
    context = search(" ".join(previous + [body.question]))
    print("search (Cloudflare + database):", round(time.time() - start, 1), "s", flush=True)

    intro = ""
    if BOT_QUESTION.search(body.question):
        intro = INTRO_AR if re.search(r"[\u0600-\u06FF]", body.question) else INTRO_EN
        context += "\n\nThe visitor was already told that you are a chatbot using embeddings, pgvector and Groq. Don't repeat that. Add one short, simple sentence that answers the rest of the question."

    start = time.time()
    res = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        reasoning_effort="medium",
        messages=[
            {"role": "system", "content": SYSTEM + context},
            *history,
            {"role": "user", "content": body.question},
        ],
    )
    print("groq:", round(time.time() - start, 1), "s", flush=True)
    return {"answer": f"{intro}\n\n{res.choices[0].message.content}".strip()}