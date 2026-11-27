from datetime import datetime, timedelta
from typing import List, Optional

from models import AlarmDecision, EventType, ScheduleEvent, UserProfile


def calculate_event_wake_time(event: ScheduleEvent, profile: UserProfile, is_bad_weather: bool = False) -> datetime:
    if event.event_type == EventType.ONLINE:
        prep_minutes = profile.online_prep_minutes
    else:
        prep_minutes = profile.offline_prep_minutes + profile.commute_minutes
        if is_bad_weather:
            prep_minutes += profile.bad_weather_buffer_minutes

    return event.start_time - timedelta(minutes=prep_minutes)

def find_first_relevant_event(events: list[ScheduleEvent], profile: UserProfile, after_time: datetime) -> ScheduleEvent | None:
    relevant_events = []
    for event in events:
        if event.start_time > after_time:
            if event.status != 'cancelled':
                if event.subgroup == None or event.subgroup == profile.subgroup:
                    relevant_events.append(event)
    if len(relevant_events) == 0:
        return None

    relevant_events = sorted(relevant_events, key=lambda e: e.start_time)
    return relevant_events[0]

def compute_next_alarm(events: list[ScheduleEvent], profile: UserProfile, now: datetime, current_alarm: Optional[datetime] = None, is_bad_weather: bool=False) -> AlarmDecision:
    target = find_first_relevant_event(events, profile, now)

    if target == None: 
        return AlarmDecision(alarm_time=None, target_event_id=None, reason="No events scheduled")

    new_alarm = calculate_event_wake_time(target, profile, is_bad_weather)

    weather_decision = False
    if is_bad_weather == True and target.event_type != EventType.ONLINE:
        weather_decision = True

    if current_alarm is not None and new_alarm > current_alarm:
        diff_alarm = new_alarm - current_alarm
        diff_alarm_minutes = diff_alarm.total_seconds() / 60
        if diff_alarm_minutes < profile.min_sleep_gain_minutes:
            return AlarmDecision(alarm_time=current_alarm, target_event_id=target.id, weather_adjusted=weather_decision, reason="Difference between two events is smaller than minimum adjustment to sleep")
    needs_confirm = False
    if target.status == "needs_confirmation":
        needs_confirm = True
    reason = f"Event - {target.title}, starting time - {target.start_time}, need of confirmation - {'Need' if needs_confirm else 'No need'}"

    return AlarmDecision(alarm_time=new_alarm, target_event_id=target.id,reason=reason, weather_adjusted=weather_decision, requires_confirmation=needs_confirm)

if __name__ == "__main__":
    profile = UserProfile(
        subgroup='1',
    )
    now = datetime(2026, 11, 28, 1, 0)
    event_1 = ScheduleEvent(
        id="evt_1",
        title="Мат анализ",
        start_time=datetime(2026, 11, 28, 8, 30),
        end_time=datetime(2026, 11, 28, 10, 0),
        event_type=EventType.OFFLINE,
        subgroup="1",
        status="active"
    )
    event_2 = ScheduleEvent(
        id="evt_2",
        title="Физика",
        start_time=datetime(2026, 11, 28, 10, 15),
        end_time=datetime(2026, 11, 28, 11, 45),
        event_type=EventType.OFFLINE,
        subgroup="1",
        status="active"
    )
    event_3 = ScheduleEvent(
        id="evt_3",
        title="ТИСДЫ",
        start_time=datetime(2026, 11, 28, 12, 0),
        end_time=datetime(2026, 11, 28, 13, 30),
        event_type=EventType.ONLINE,
        subgroup="2",
        status="active"
    )
    events = [event_1, event_2, event_3]
    res_1 = compute_next_alarm(events, profile, now)
    print(res_1)
    event_1.status = "cancelled"
    res_2 = compute_next_alarm(events, profile, now, current_alarm=res_1.alarm_time, is_bad_weather=True)
    print(res_2)
