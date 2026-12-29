import calendar
from datetime import date, datetime, time, timedelta
from html import escape

import streamlit as st

from api_client import APIError, media_url, request


token = st.session_state.token


def api(method, path, **kwargs):
    return request(method, path, token=token, **kwargs)


st.markdown('<div class="hero-title">아이돌 일정 관리</div>', unsafe_allow_html=True)

try:
    idols = api("GET", "/idols")["idols"]
    idol_ids = [idol["idol_id"] for idol in idols]
    selected_id = st.selectbox(
        "아이돌", idol_ids,
        format_func=lambda idol_id: next(item["name"] for item in idols if item["idol_id"] == idol_id),
    )
    idol = next(item for item in idols if item["idol_id"] == selected_id)
    today = date.today()
    if st.session_state.get("manager_idol") != selected_id:
        st.session_state.manager_idol = selected_id
        st.session_state.calendar_year = today.year
        st.session_state.calendar_month = today.month

    form_column, calendar_column = st.columns([1, 2], gap="large")
    with form_column, st.container(key="manager_form"):
        st.markdown(
            f'<div class="manager-idol"><img src="{escape(media_url(idol["image_url"]), quote=True)}" alt="{escape(idol["name"], quote=True)}">'
            f'<span><strong>{escape(idol["name"])}</strong><small>일정 등록</small></span></div>',
            unsafe_allow_html=True,
        )
        with st.form("schedule_form", clear_on_submit=True, border=False):
            title = st.text_input("제목")
            kind = st.text_input("종류", placeholder="예: 라이브 방송")
            starts_date = st.date_input("날짜", value=today + timedelta(days=1))
            starts_time = st.time_input("시각", value=time(20, 0), step=900)
            submitted = st.form_submit_button("일정 등록", type="primary", width="stretch")
        if submitted:
            if not title.strip() or not kind.strip():
                st.warning("제목과 종류를 입력해 주세요.")
            else:
                starts_at = datetime.combine(starts_date, starts_time).strftime("%Y-%m-%dT%H:%M")
                created = api(
                    "POST", "/manager/schedules",
                    json={"idol_id": selected_id, "title": title, "kind": kind, "starts_at": starts_at},
                )
                st.session_state.calendar_year = starts_date.year
                st.session_state.calendar_month = starts_date.month
                st.success(f"{created['title']} 일정을 등록했어요.")
                st.rerun()

    with calendar_column:
        heading, previous, following = st.columns([5, 1, 1], vertical_alignment="center")
        year = st.session_state.calendar_year
        month = st.session_state.calendar_month
        with heading:
            st.subheader(f"{year}년 {month}월 · {idol['name']}")
        with previous:
            if st.button("◀", help="이전 달", width="stretch"):
                st.session_state.calendar_year = year - 1 if month == 1 else year
                st.session_state.calendar_month = 12 if month == 1 else month - 1
                st.rerun()
        with following:
            if st.button("▶", help="다음 달", width="stretch"):
                st.session_state.calendar_year = year + 1 if month == 12 else year
                st.session_state.calendar_month = 1 if month == 12 else month + 1
                st.rerun()
        schedules = api(
            "GET", f"/idols/{selected_id}/schedules",
            params={"month": f"{year:04d}-{month:02d}"},
        )["schedules"]
        with st.container(key="manager_calendar"):
            for label, column in zip("월화수목금토일", st.columns(7)):
                column.markdown(f"**{label}**")
            for week_number, week in enumerate(calendar.monthcalendar(year, month)):
                for weekday, (day, column) in enumerate(zip(week, st.columns(7, gap="small"))):
                    with column, st.container(key=f"day_{week_number}_{weekday}"):
                        if day:
                            st.markdown(f"**{day}**")
                            for item in schedules:
                                if item["starts_at"][:10] == f"{year:04d}-{month:02d}-{day:02d}":
                                    st.caption(f"{item['starts_at'][11:16]} {item['title']}")
                        else:
                            st.write(" ")
        st.subheader("이달의 일정")
        if not schedules:
            st.info("이달에 등록된 일정이 없어요.")
        for number, item in enumerate(schedules):
            with st.container(key=f"card_month_{number}"):
                st.caption(item["kind"])
                st.write(f"**{item['title']}** · {item['starts_at'].replace('T', ' ')}")
except APIError as error:
    st.error(str(error))
