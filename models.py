from enum import Enum
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Literal, Optional


class EventType(str, Enum):
    ONLINE = "online"    # Звонок / дистант (нужно ~15 мин на сборы)
    OFFLINE = "offline"  # Пара в унике / очная встреча (сборы + дорога)
    EXAM = "exam"        # Экзамен / важное событие (Guardrail: нельзя отменять без подтверждения!)

class UserProfile(BaseModel):
    subgroup: str = Field(default="1", description="Подгруппа студента (чтобы игнорировать чужие отмены)")
    online_prep_minutes: int = Field(default=15, ge=0)
    offline_prep_minutes: int = Field(default=40, ge=0)
    commute_minutes: int = Field(default=35, ge=0)
    bad_weather_buffer_minutes: int = Field(default=15, ge=0)
    min_sleep_gain_minutes: int = Field(default=25, ge=0, description="Минимальный выигрыш сна для переноса будильника")
    latitude: float = Field(default=44.8176, description="Широта города для прогноза погоды Open-Meteo")
    longitude: float = Field(default=20.4569, description="Долгота города для прогноза погоды Open-Meteo")

class ScheduleEvent(BaseModel):
    id: str
    title: str
    start_time: datetime
    end_time: datetime
    event_type: EventType
    subgroup: Optional[str] = None
    status: Literal["active", "cancelled", "needs_confirmation"] = "active"

class AlarmDecision(BaseModel):
    alarm_time: Optional[datetime] = None
    target_event_id: Optional[str] = None
    reason: str
    weather_adjusted: bool = False
    requires_confirmation: bool = False

if __name__ == "__main__":
    profile = UserProfile(subgroup="1", commute_minutes=40)

    event = ScheduleEvent(
        id="evt_1",
        title="Математический анализ",
        start_time=datetime(2026, 11, 28, 8, 30),
        end_time=datetime(2026, 11, 28, 10, 0),
        event_type=EventType.OFFLINE,
        subgroup="1",
    )

    print("Profile:", profile.model_dump())
    print("Event:", event.model_dump_json(indent=2))

