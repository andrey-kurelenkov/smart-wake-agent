import json
import os
from datetime import datetime, timedelta
from google import genai
from google.genai import types
import time


from dotenv import load_dotenv

from llm_tools import AgentAction, fetch_is_bad_weather
load_dotenv()
client = genai.Client(http_options=types.HttpOptions(timeout=10000))


def parse_chat_message(message_text: str, schedule: list[dict], current_time: datetime) -> AgentAction:
    system_prompt = "Ты — ассистент расписания студента. Твоя задача — проанализировать сообщение из чата и решить, влияет ли оно на расписание. Не выдумывай факты: если сообщение не касается ни одной пары из списка (мем, флуд, вопрос без ответа) — ставь action = 'ignore'. Если формулировка двусмысленная (например, «может перенесём первую пару?», без точного решения или непонятно какую именно пару) — ставь action = 'flag_ambiguous'. В evidence_quote копируй дословную цитату из сообщения, на которой основано решение.Обязательно указывай target_event_id из переданного расписания (например, math_1 или algo_2), если сообщение касается конкретной пары"
    user_prompt = f'Текущее время: {current_time}, Расписание пар: {schedule}, текст нового сообщения из чата: {message_text}'
    models = ("gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.7-flash")

    for model_name in models:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_schema=AgentAction,
                    temperature=0,
                ),
            )
            return response.parsed
        except Exception as e:
            last_error = e
            time.sleep(0.5)
            continue

    return AgentAction(
        action="flag_ambiguous",
        confidence="low",
        evidence_quote=message_text,
        reasoning=f"All models failed or timed out, keeping schedule unchanged: {last_error}",
    )



def calculate_wake_up_time(schedule: list[dict], chat_messages: list[str],current_time: datetime,  latitude: float, longitude: float, prep_minutes: int = 60):
    if not schedule:
        return None
    target_event = schedule[0]
    event_idx = 0
    final_event_time = datetime.fromisoformat(schedule[event_idx]["start_time"])
    for msg in chat_messages:
        decision = parse_chat_message(msg, schedule=schedule, current_time=current_time)
        print(decision) 
        if decision.target_event_id == target_event["id"]:
            if decision.action == "cancel" and decision.confidence == "high":
                event_idx += 1
                if event_idx >= len(schedule):
                    return None
                else: 
                    final_event_time = datetime.fromisoformat(schedule[event_idx]["start_time"])
            elif decision.action == "reschedule" and decision.confidence == "high" and decision.new_start_time is not None:
                final_event_time = decision.new_start_time
            elif decision.action == "flag_ambiguous":
                print(f"Неясное сообщение: '{decision.evidence_quote}' — {decision.reasoning}")
    is_bad_weather = fetch_is_bad_weather(latitude, longitude, final_event_time)
    total_prep = prep_minutes + 20 if is_bad_weather else prep_minutes

    return final_event_time - timedelta(minutes=total_prep)


if __name__ == "__main__":
    now = datetime(2026, 11, 27, 20, 0)

    test_schedule = [
        {
            "id": "math_1",
            "title": "Математический анализ",
            "start_time": "2026-11-28T09:00:00",
            "location": "Аудитория 304",
        },
        {
            "id": "algo_2",
            "title": "Алгоритмы и структуры данных",
            "start_time": "2026-11-28T11:00:00",
            "location": "Аудитория 105",
        },
    ]

    test_messages = [
        "Кто скинет конспект с прошлой недели?",
        "матан в 9 отменяется",
        "А алгоритмы может пораньше начнём, часов в 10? Пока не точно.",
    ]

    wake_up = calculate_wake_up_time(
        schedule=test_schedule,
        chat_messages=test_messages,
        current_time=now,
        latitude=44.8176,
        longitude=20.4569,
        prep_minutes=60,
    )

    print(f"Итоговое время будильника: {wake_up}")


                
