pip install streamlit pandas streamlit-calendar

import streamlit as st
import pandas as pd
import json
import uuid
from pathlib import Path
from datetime import date, time, timedelta

from streamlit_calendar import calendar

# ==================================================
# 1. 기본 설정
# ==================================================

st.set_page_config(
    page_title="Study Flow",
    page_icon="📅",
    layout="wide"
)

DATA_FILE = Path(__file__).with_name("study_flow_data.json")

WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]

WEEKDAY_INDEX = {
    day: index for index, day in enumerate(WEEKDAYS)
}

PRIORITY_ORDER = {
    "높음": 0,
    "보통": 1,
    "낮음": 2
}

# ==================================================
# 2. 디자인
# ==================================================

st.markdown("""
<style>
.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

.subtitle {
    color: #888888;
    font-size: 15px;
    margin-top: -12px;
}

div[data-testid="stMetric"] {
    background: rgba(128,128,128,0.08);
    padding: 15px;
    border-radius: 12px;
}

div.stButton > button {
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)

# ==================================================
# 3. 데이터 저장 및 불러오기
# ==================================================

def load_data():

    if DATA_FILE.exists():

        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)

            return {
                "events": data.get("events", []),
                "tasks": data.get("tasks", [])
            }

        except (json.JSONDecodeError, OSError):
            st.error("저장된 데이터를 읽지 못했습니다.")

    return {
        "events": [],
        "tasks": []
    }


def save_data():

    data = {
        "events": st.session_state.events,
        "tasks": st.session_state.tasks
    }

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(
            data,
            f,
            ensure_ascii=False,
            indent=4
        )


if "initialized" not in st.session_state:

    data = load_data()

    st.session_state.events = data["events"]
    st.session_state.tasks = data["tasks"]

    st.session_state.initialized = True


if "selected_date" not in st.session_state:
    st.session_state.selected_date = date.today()


if "generated_plan" not in st.session_state:
    st.session_state.generated_plan = None


# ==================================================
# 4. 시간 관련 함수
# ==================================================

def to_minutes(value):

    if isinstance(value, str):
        value = time.fromisoformat(value)

    return value.hour * 60 + value.minute


def format_time(minutes):

    return (
        f"{minutes // 60:02d}:"
        f"{minutes % 60:02d}"
    )


def occurs_on(item, target_date):

    start_date = date.fromisoformat(item["date"])

    repeat = item.get("repeat", "없음")

    until = date.fromisoformat(
        item.get("repeat_until", item["date"])
    )

    if target_date < start_date or target_date > until:
        return False

    if repeat == "없음":
        return target_date == start_date

    if repeat == "매일":
        return True

    if repeat == "매주":

        weekdays = item.get(
            "weekdays",
            [start_date.weekday()]
        )

        return target_date.weekday() in weekdays

    return False


def get_items_for_date(items, target_date):

    return [
        item for item in items
        if occurs_on(item, target_date)
    ]


# ==================================================
# 5. 룰렛형 시간 선택
# ==================================================

def time_wheel(label, prefix, default_hour=9, default_minute=0):

    st.caption(label)

    col1, col2 = st.columns(2)

    with col1:

        hour = st.selectbox(
            "시",
            options=list(range(24)),
            index=default_hour,
            format_func=lambda x: f"{x:02d}시",
            key=f"{prefix}_hour"
        )

    with col2:

        minutes = st.selectbox(
            "분",
            options=list(range(0, 60, 5)),
            index=default_minute // 5,
            format_func=lambda x: f"{x:02d}분",
            key=f"{prefix}_minute"
        )

    return time(hour, minutes)


# ==================================================
# 6. 상단 화면
# ==================================================

st.title("📅 Study Flow")

st.markdown(
    '<p class="subtitle">Your day, organized.</p>',
    unsafe_allow_html=True
)

st.write(
    "해야 할 일과 일정을 입력하면 "
    "나만의 하루 계획을 만들어 드려요!"
)

st.divider()


# ==================================================
# STEP 1. 캘린더 및 고정 일정
# ==================================================

st.header("STEP 1. 📆 일정 캘린더")

st.caption(
    "학교, 학원, 약속 등 고정 일정을 관리하세요."
)

view = st.radio(
    "캘린더 보기",
    ["월간", "주간"],
    horizontal=True,
    key="calendar_view"
)

selected_date = st.date_input(
    "계획을 확인할 날짜",
    value=st.session_state.selected_date,
    key="date_selector"
)

if selected_date != st.session_state.selected_date:

    st.session_state.selected_date = selected_date
    st.session_state.generated_plan = None


# ==================================================
# 7. 캘린더 일정 표시
# ==================================================

range_start = selected_date - timedelta(days=40)
range_end = selected_date + timedelta(days=90)

calendar_events = []

current_day = range_start

while current_day <= range_end:

    # 고정 일정
    for event in get_items_for_date(
        st.session_state.events,
        current_day
    ):

        calendar_events.append({

            "id": f"{event['id']}_{current_day}",

            "title": "📌 " + event["name"],

            "start": (
                f"{current_day.isoformat()}T"
                f"{event['start']}:00"
            ),

            "end": (
                f"{current_day.isoformat()}T"
                f"{event['end']}:00"
            ),

            "backgroundColor": "#3977D5",
            "borderColor": "#3977D5",

            "extendedProps": {
                "master_id": event["id"],
                "kind": "event"
            }
        })

    # 할 일
    for task in get_items_for_date(
        st.session_state.tasks,
        current_day
    ):

        calendar_events.append({

            "id": f"{task['id']}_{current_day}",

            "title": "📝 " + task["name"],

            "start": current_day.isoformat(),

            "allDay": True,

            "backgroundColor": "#16A085",
            "borderColor": "#16A085",

            "extendedProps": {
                "master_id": task["id"],
                "kind": "task"
            }
        })

    current_day += timedelta(days=1)


calendar_options = {

    "initialView": (
        "dayGridMonth"
        if view == "월간"
        else "timeGridWeek"
    ),

    "locale": "ko",

    "height": 650,

    "headerToolbar": {
        "left": "prev,next today",
        "center": "title",
        "right": ""
    },

    "editable": False,
    "selectable": True,
    "dayMaxEvents": True,

    "slotMinTime": "06:00:00",
    "slotMaxTime": "24:00:00",
    "slotDuration": "00:30:00",

    "allDaySlot": True
}


calendar_data = calendar(

    events=calendar_events,

    options=calendar_options,

    callbacks=[
        "dateClick",
        "eventClick"
    ],

    key="study_flow_calendar"
)


# 캘린더 날짜 클릭 처리
if isinstance(calendar_data, dict):

    callback_type = calendar_data.get("callback")

    clicked = ""

    if callback_type == "dateClick":

        clicked = calendar_data.get(
            "dateClick", {}
        ).get("date", "")

    elif callback_type == "eventClick":

        clicked = calendar_data.get(
            "eventClick", {}
        ).get("event", {}).get("start", "")

    if clicked:

        try:

            new_date = date.fromisoformat(clicked[:10])

            if new_date != st.session_state.selected_date:

                st.session_state.selected_date = new_date
                st.session_state.generated_plan = None

                st.rerun()

        except ValueError:
            pass


st.caption(
    "🔵 파란색: 고정 일정 | 🟢 초록색: 해야 할 일"
)


# ==================================================
# 8. 고정 일정 등록
# ==================================================

st.subheader("📌 고정 일정 등록")

with st.expander("새로운 일정 추가하기"):

    with st.form("event_form"):

        event_name = st.text_input(
            "일정 이름",
            placeholder="예: 학교, 학원"
        )

        event_date = st.date_input(
            "시작 날짜",
            value=selected_date,
            key="event_date"
        )

        start_time = time_wheel(
            "시작 시간",
            "event_start",
            9,
            0
        )

        end_time = time_wheel(
            "종료 시간",
            "event_end",
            16,
            0
        )

        repeat = st.selectbox(
            "반복 설정",
            ["없음", "매일", "매주"]
        )

        weekdays = []

        if repeat == "매주":

            selected_days = st.multiselect(
                "반복할 요일",
                WEEKDAYS,
                default=[
                    WEEKDAYS[event_date.weekday()]
                ]
            )

            weekdays = [
                WEEKDAY_INDEX[d]
                for d in selected_days
            ]

        repeat_until = st.date_input(
            "반복 종료 날짜",
            value=event_date + timedelta(days=90)
        )

        submitted = st.form_submit_button(
            "일정 등록",
            use_container_width=True
        )

        if submitted:

            if not event_name.strip():

                st.error("일정 이름을 입력해 주세요.")

            elif start_time >= end_time:

                st.error("종료 시간은 시작 시간보다 늦어야 합니다.")

            elif repeat == "매주" and not weekdays:

                st.error("반복할 요일을 선택해 주세요.")

            elif repeat != "없음" and repeat_until < event_date:

                st.error("반복 종료 날짜를 확인해 주세요.")

            else:

                new_event = {

                    "id": str(uuid.uuid4()),

                    "name": event_name.strip(),

                    "date": event_date.isoformat(),

                    "start": start_time.strftime("%H:%M"),

                    "end": end_time.strftime("%H:%M"),

                    "repeat": repeat,

                    "repeat_until": (
                        repeat_until.isoformat()
                        if repeat != "없음"
                        else event_date.isoformat()
                    ),

                    "weekdays": weekdays
                }

                st.session_state.events.append(new_event)

                save_data()

                st.session_state.generated_plan = None

                st.success("일정이 등록되었습니다!")

                st.rerun()


# ==================================================
# 9. 등록된 고정 일정 관리
# ==================================================

with st.expander("등록된 고정 일정 관리"):

    if not st.session_state.events:

        st.info("등록된 일정이 없습니다.")

    for event in st.session_state.events:

        c1, c2 = st.columns([5, 1])

        c1.write(
            f"📌 **{event['name']}**  \n"
            f"{event['date']} | "
            f"{event['start']}~{event['end']} | "
            f"{event['repeat']}"
        )

        if c2.button(
            "삭제",
            key=f"event_del_{event['id']}"
        ):

            st.session_state.events = [

                e for e in st.session_state.events

                if e["id"] != event["id"]
            ]

            save_data()

            st.session_state.generated_plan = None

            st.rerun()


st.divider()


# ==================================================
# STEP 2. 해야 할 일 관리
# ==================================================

st.header("STEP 2. 📝 해야 할 일 관리")

st.caption(
    "공부할 내용, 마감일, 예상 소요 시간과 중요도를 입력하세요."
)


# ==================================================
# 10. 할 일 등록
# ==================================================

with st.expander("새로운 할 일 추가하기"):

    with st.form("task_form"):

        task_name = st.text_input(
            "할 일 이름",
            placeholder="예: 수학 문제집 풀기"
        )

        task_date = st.date_input(
            "공부할 날짜",
            value=selected_date,
            key="task_date"
        )

        deadline = st.date_input(
            "마감일",
            value=task_date + timedelta(days=1)
        )

        duration = st.number_input(
            "예상 소요 시간 (분)",
            min_value=10,
            max_value=600,
            value=60,
            step=10
        )

        priority = st.select_slider(
            "중요도",
            options=["낮음", "보통", "높음"],
            value="보통"
        )

        task_repeat = st.selectbox(
            "반복 설정",
            ["없음", "매일", "매주"],
            key="task_repeat"
        )

        task_weekdays = []

        if task_repeat == "매주":

            selected_task_days = st.multiselect(
                "반복할 요일",
                WEEKDAYS,
                default=[
                    WEEKDAYS[task_date.weekday()]
                ],
                key="task_weekdays"
            )

            task_weekdays = [
                WEEKDAY_INDEX[d]
                for d in selected_task_days
            ]

        task_repeat_until = st.date_input(
            "반복 종료 날짜",
            value=task_date + timedelta(days=30),
            key="task_repeat_until"
        )

        task_submitted = st.form_submit_button(
            "할 일 등록",
            use_container_width=True
        )

        if task_submitted:

            if not task_name.strip():

                st.error("할 일 이름을 입력해 주세요.")

            elif deadline < task_date:

                st.error("마감일은 공부할 날짜보다 빠를 수 없습니다.")

            elif task_repeat == "매주" and not task_weekdays:

                st.error("반복할 요일을 선택해 주세요.")

            elif task_repeat != "없음" and task_repeat_until < task_date:

                st.error("반복 종료 날짜를 확인해 주세요.")

            else:

                new_task = {

                    "id": str(uuid.uuid4()),

                    "name": task_name.strip(),

                    "date": task_date.isoformat(),

                    "deadline": deadline.isoformat(),

                    "duration": int(duration),

                    "priority": priority,

                    "repeat": task_repeat,

                    "repeat_until": (
                        task_repeat_until.isoformat()
                        if task_repeat != "없음"
                        else task_date.isoformat()
                    ),

                    "weekdays": task_weekdays
                }

                st.session_state.tasks.append(new_task)

                save_data()

                st.session_state.generated_plan = None

                st.success("할 일이 등록되었습니다!")

                st.rerun()


# ==================================================
# 11. 등록된 할 일 관리
# ==================================================

with st.expander("등록된 할 일 관리"):

    if not st.session_state.tasks:

        st.info("등록된 할 일이 없습니다.")

    for task in st.session_state.tasks:

        c1, c2 = st.columns([5, 1])

        c1.write(
            f"📚 **{task['name']}**  \n"
            f"{task['date']} | "
            f"{task['duration']}분 | "
            f"중요도: {task['priority']} | "
            f"마감: {task['deadline']}"
        )

        if c2.button(
            "삭제",
            key=f"task_del_{task['id']}"
        ):

            st.session_state.tasks = [

                t for t in st.session_state.tasks

                if t["id"] != task["id"]
            ]

            save_data()

            st.session_state.generated_plan = None

            st.rerun()


st.divider()


# ==================================================
# STEP 3. 자동 계획 생성 알고리즘
# ==================================================

def make_plan(target_date, start, end):

    start_min = start * 60
    end_min = end * 60

    if start_min >= end_min:

        return None, None, "종료 시간은 시작 시간보다 늦어야 합니다."

    fixed_events = get_items_for_date(
        st.session_state.events,
        target_date
    )

    tasks = get_items_for_date(
        st.session_state.tasks,
        target_date
    )

    fixed = []

    for event in fixed_events:

        s = to_minutes(event["start"])
        e = to_minutes(event["end"])

        if s < start_min or e > end_min:

            return None, None, (
                f"'{event['name']}' 일정이 "
                "하루 계획 시간 범위를 벗어났습니다."
            )

        fixed.append({

            "name": event["name"],
            "start": s,
            "end": e,
            "type": "고정 일정"

        })

    fixed.sort(key=lambda x: x["start"])

    # 고정 일정 중복 검사
    for i in range(1, len(fixed)):

        if fixed[i]["start"] < fixed[i-1]["end"]:

            return None, None, "고정 일정끼리 시간이 겹칩니다."

    # 빈 시간 계산
    free_slots = []

    cursor = start_min

    for event in fixed:

        if cursor < event["start"]:

            free_slots.append(
                (cursor, event["start"])
            )

        cursor = max(cursor, event["end"])

    if cursor < end_min:

        free_slots.append(
            (cursor, end_min)
        )

    # 우선순위 및 마감일 기준 정렬
    pending = sorted(

        tasks,

        key=lambda x: (

            PRIORITY_ORDER[x["priority"]],

            x["deadline"],

            x["duration"]

        )
    )

    plan = []

    for slot_start, slot_end in free_slots:

        cursor = slot_start

        while pending:

            remaining = slot_end - cursor

            selected = None

            for i, task in enumerate(pending):

                if task["duration"] <= remaining:

                    selected = i
                    break

            if selected is None:
                break

            task = pending.pop(selected)

            task_end = cursor + task["duration"]

            plan.append({

                "name": task["name"],

                "start": cursor,

                "end": task_end,

                "type": "공부"

            })

            cursor = task_end

            # 공부 사이 10분 휴식
            if pending:

                can_fit = any(

                    t["duration"] <= slot_end - cursor - 10

                    for t in pending

                )

                if can_fit:

                    plan.append({

                        "name": "휴식",

                        "start": cursor,

                        "end": cursor + 10,

                        "type": "휴식"

                    })

                    cursor += 10

    return plan, pending, None


# ==================================================
# STEP 3. 화면
# ==================================================

st.header("STEP 3. ✨ 하루 계획 자동 생성")

st.caption(
    "선택한 날짜의 일정을 분석해 빈 시간에 공부 계획을 배치합니다."
)

c1, c2 = st.columns(2)

with c1:

    day_start = st.selectbox(
        "하루 시작 시간",
        list(range(5, 13)),
        index=2,
        format_func=lambda x: f"{x:02d}:00"
    )

with c2:

    day_end = st.selectbox(
        "하루 종료 시간",
        list(range(13, 25)),
        index=10,
        format_func=lambda x: (
            "24:00" if x == 24 else f"{x:02d}:00"
        )
    )


if st.button(
    "✨ 나만의 하루 계획 생성하기",
    use_container_width=True,
    type="primary"
):

    plan, pending, error = make_plan(
        selected_date,
        day_start,
        day_end
    )

    if error:

        st.error(error)

    else:

        st.session_state.generated_plan = {

            "date": selected_date.isoformat(),

            "plan": plan,

            "pending": pending,

            "start": day_start,

            "end": day_end

        }

        st.success("하루 계획이 생성되었습니다!")


# ==================================================
# STEP 4. 결과 확인
# ==================================================

st.divider()

st.header("STEP 4. 📊 나의 하루 계획")

result = st.session_state.generated_plan

if result is None:

    st.info(
        "먼저 STEP 1과 STEP 2에서 일정을 입력한 뒤 "
        "계획을 생성해 주세요."
    )

elif result["date"] != selected_date.isoformat():

    st.info(
        "선택한 날짜의 계획이 없습니다. "
        "해당 날짜의 계획을 새로 생성해 주세요."
    )

else:

    all_items = [
        item.copy()
        for item in result["plan"]
    ]

    for event in get_items_for_date(
        st.session_state.events,
        selected_date
    ):

        all_items.append({

            "name": event["name"],

            "start": to_minutes(event["start"]),

            "end": to_minutes(event["end"]),

            "type": "고정 일정"

        })

    all_items.sort(
        key=lambda x: x["start"]
    )

    study_time = sum(

        item["end"] - item["start"]

        for item in result["plan"]

        if item["type"] == "공부"
    )

    rest_time = sum(

        item["end"] - item["start"]

        for item in result["plan"]

        if item["type"] == "휴식"
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "공부 예정 시간",
        f"{study_time // 60}시간 {study_time % 60}분"
    )

    c2.metric(
        "휴식 시간",
        f"{rest_time}분"
    )

    c3.metric(
        "미배치 할 일",
        f"{len(result['pending'])}개"
    )

    st.subheader(
        f"📅 {selected_date.strftime('%Y년 %m월 %d일')} 계획표"
    )

    rows = []

    for item in all_items:

        rows.append({

            "시작": format_time(item["start"]),

            "종료": format_time(item["end"]),

            "일정": item["name"],

            "구분": item["type"]

        })

    if rows:

        st.dataframe(

            pd.DataFrame(rows),

            use_container_width=True,

            hide_index=True

        )

    else:

        st.info("아직 배치된 일정이 없습니다.")

    st.subheader("📌 배치하지 못한 할 일")

    if result["pending"]:

        for task in result["pending"]:

            st.warning(
                f"{task['name']} "
                f"({task['duration']}분) "
                f"| 중요도: {task['priority']}"
            )

        st.info(
            "남은 시간에 배치할 수 없는 일정입니다."
        )

    else:

        st.success(
            "모든 할 일이 계획에 포함되었습니다!"
        )


# ==================================================
# 하단 정보
# ==================================================

st.divider()

st.caption(
    "STUDY FLOW | Plan your day, your way."
)

st.caption(
    "데이터는 study_flow_data.json 파일에 저장됩니다."
)
