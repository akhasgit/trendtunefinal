from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


def test_analyse_trends_with_no_history(monkeypatch):
    monkeypatch.setattr(main, "_get_firestore_client", lambda: object())
    monkeypatch.setattr(main, "_load_chat_history", lambda db, user, chat, n=20: [])

    response = client.post("/analyse_trends", data={"user_id": "u1", "chat_id": "c1"})

    assert response.status_code == 200
    assert response.json() == {"message": "No chat history found."}


def test_ask_ai_returns_orchestrator_answer(monkeypatch):
    monkeypatch.setattr(main, "_get_firestore_client", lambda: object())
    monkeypatch.setattr(main, "_load_chat_history", lambda db, user, chat, n=20: [])
    monkeypatch.setattr(main, "_condense_query", lambda history, prompt, model="gpt-4o": prompt.upper())
    monkeypatch.setattr(main, "_extract_user_data_csv", lambda db, user: None)
    monkeypatch.setattr(main, "orchestrate_with_llm", lambda q: f"answer to {q}")

    response = client.post("/ask_ai", data={"userid": "u1", "chatId": "c1", "prompt": "what sells?"})

    assert response.status_code == 200
    assert response.json() == "answer to WHAT SELLS?"


def test_ask_ai_requires_prompt():
    response = client.post("/ask_ai", data={"userid": "u1", "chatId": "c1"})

    assert response.status_code == 422
