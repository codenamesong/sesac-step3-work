"use client";

import { useCallback, useEffect, useState } from "react";
import { api, media, when, type Idol, type Schedule } from "@/lib/api";

const pad = (n: number) => String(n).padStart(2, "0");
const dateText = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

export default function Manager() {
  const [idols, setIdols] = useState<Idol[]>([]);
  const [idolId, setIdolId] = useState<number | null>(null);
  // 이 화면은 로그인 확인 뒤 브라우저에서만 그려지므로 오늘 날짜를 바로 읽어도 됩니다.
  const [month, setMonth] = useState(() => new Date(new Date().getFullYear(), new Date().getMonth(), 1));
  const [schedules, setSchedules] = useState<Schedule[]>([]);
  const [message, setMessage] = useState({ text: "", ok: false });

  const key = `${month.getFullYear()}-${pad(month.getMonth() + 1)}`;
  const idol = idols.find((item) => item.idol_id === idolId);
  const fail = (e: Error) => setMessage({ text: e.message, ok: false });

  useEffect(() => {
    api<{ idols: Idol[] }>("GET", "/idols").then((data) => {
      setIdols(data.idols);
      setIdolId(data.idols[0]?.idol_id ?? null);
    }, fail);
  }, []);

  const load = useCallback(() => {
    if (idolId === null) return;
    api<{ schedules: Schedule[] }>("GET", `/idols/${idolId}/schedules?month=${key}`)
      .then((data) => setSchedules(data.schedules), fail);
  }, [idolId, key]);

  useEffect(load, [load]);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const element = event.currentTarget;
    const form = new FormData(element);
    const title = String(form.get("title")).trim();
    const kind = String(form.get("kind")).trim();
    const date = String(form.get("date"));
    const time = String(form.get("time"));
    if (!title || !kind || !date || !time) return setMessage({ text: "제목, 종류, 날짜, 시각을 입력해 주세요.", ok: false });
    try {
      await api("POST", "/manager/schedules", { idol_id: idolId, title, kind, starts_at: `${date}T${time}` });
      setMessage({ text: `${title} 일정을 등록했어요.`, ok: true });
      element.reset();
      const [year, m] = date.split("-").map(Number);
      if (`${year}-${pad(m)}` === key) load();
      else setMonth(new Date(year, m - 1, 1));
    } catch (e) {
      fail(e as Error);
    }
  }

  const tomorrow = new Date(Date.now() + 24 * 60 * 60 * 1000);
  const blanks = (month.getDay() + 6) % 7; // 월요일부터 시작
  const days = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
  const move = (step: number) => setMonth(new Date(month.getFullYear(), month.getMonth() + step, 1));

  return (
    <div className="wide">
      <h1>아이돌 일정 관리</h1>
      <label className="select">아이돌
        <select value={idolId ?? ""} onChange={(e) => { setIdolId(Number(e.target.value)); setMessage({ text: "", ok: false }); }}>
          {idols.map((item) => <option key={item.idol_id} value={item.idol_id}>{item.name}</option>)}
        </select>
      </label>
      <div className="manager">
        <section className="card">
          {idol && (
            <div className="post-meta">
              <span className="avatar"><img src={media(idol.image_url)} alt="" /></span>
              <span><strong>{idol.name}</strong><br /><small className="muted">일정 등록</small></span>
            </div>
          )}
          <form onSubmit={submit}>
            <label>제목<input name="title" /></label>
            <label>종류<input name="kind" placeholder="예: 라이브 방송" /></label>
            <label>날짜<input name="date" type="date" defaultValue={dateText(tomorrow)} /></label>
            <label>시각<input name="time" type="time" step={900} defaultValue="20:00" /></label>
            <button className="primary block">일정 등록</button>
          </form>
          {message.text && <p className={message.ok ? "info" : "alert"}>{message.text}</p>}
        </section>
        <section>
          <div className="row between">
            <h3>{month.getFullYear()}년 {month.getMonth() + 1}월 · {idol?.name}</h3>
            <div className="row">
              <button aria-label="이전 달" onClick={() => move(-1)}>◀</button>
              <button aria-label="다음 달" onClick={() => move(1)}>▶</button>
            </div>
          </div>
          <div className="calendar">
            {[..."월화수목금토일"].map((label) => <strong key={label}>{label}</strong>)}
            {Array.from({ length: blanks }, (_, i) => <div key={`blank-${i}`} />)}
            {Array.from({ length: days }, (_, i) => (
              <div key={i} className="day">
                <strong>{i + 1}</strong>
                {schedules.filter((s) => s.starts_at.slice(0, 10) === `${key}-${pad(i + 1)}`).map((s) => (
                  <small key={s.schedule_id}>{s.starts_at.slice(11, 16)} {s.title}</small>
                ))}
              </div>
            ))}
          </div>
          <h3>이달의 일정</h3>
          {schedules.length === 0 && <p className="info">이달에 등록된 일정이 없어요.</p>}
          {schedules.map((item) => (
            <div key={item.schedule_id} className="card">
              <small className="muted">{item.kind}</small>
              <div><strong>{item.title}</strong> · {when(item.starts_at)}</div>
            </div>
          ))}
        </section>
      </div>
    </div>
  );
}
