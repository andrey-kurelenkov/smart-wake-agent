from datetime import datetime, timedelta
from typing import Literal, Optional

import requests
from pydantic import BaseModel, Field


class AgentAction(BaseModel):
    action: Literal["cancel", "reschedule", "flag_ambiguous", "ignore"]
    target_event_id: Optional[str] = None
    new_start_time: Optional[datetime] = None
    confidence: Literal["high", "medium", "low"]
    evidence_quote: str
    reasoning: str

def fetch_is_bad_weather(latitude: float, longitude: float, target_time: datetime) -> bool:
    url = "https://api.open-meteo.com/v1/forecast"
    params ={
        "latitude": latitude,
        "longitude": longitude,
        "hourly": "precipitation,weathercode",
        "forecast_days": 2,
        "timezone": "auto",
    }
    try:
        response = requests.get(url, params=params, timeout=5) 
        response.raise_for_status()
        data = response.json()
        times = data["hourly"]["time"]
        precipitations = data["hourly"]["precipitation"]
        weathercodes = data["hourly"]["weathercode"]
        prev_time = target_time - timedelta(hours=1)
        prev_time_str = prev_time.strftime("%Y-%m-%dT%H:00")
        target_time_str = target_time.strftime("%Y-%m-%dT%H:00")
        hours_to_check = [prev_time_str, target_time_str]
        for hour_str in hours_to_check:
            if hour_str in times:
                idx = times.index(hour_str)
                if precipitations[idx] > 0.5 or weathercodes[idx] >= 51:
                    return True
        return False
    except Exception as e:
        print("ОШИБКА:", e)
        return False

if __name__ == "__main__":
    tomorrow_morning = datetime.now() + timedelta(hours=12)
    is_bad = fetch_is_bad_weather(44.8176, 20.4569, tomorrow_morning)
    print(f"Плохая погода в Белграде на {tomorrow_morning}: {is_bad}")

    
