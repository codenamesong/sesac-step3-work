"use client";

import { useEffect, useRef, useState } from "react";
import { streamPost, type Idol } from "@/lib/api";

type Live = { content: string; label: string; photo: boolean; text: string; error: string };

/** 게시글을 올리고 아이돌 댓글을 받는 대로 보여 줍니다. */
export default function Composer({ idol, nickname, onDone }: {
  idol: Idol;
  nickname: string;
  onDone: (postId: number) => void;
}) {
  const [content, setContent] = useState("");
  const [warning, setWarning] = useState("");
  const [live, setLive] = useState<Live | null>(null);
  const [busy, setBusy] = useState(false);
  const mounted = useRef(true);

  useEffect(() => {
    mounted.current = true;
    return () => { mounted.current = false; };
  }, []);

  // 댓글을 받는 동안 새로 고치면 글이 저장되지 않을 수 있어 한 번 묻습니다.
  useEffect(() => {
    if (!busy) return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [busy]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    const text = content.trim();
    setWarning(text ? "" : "내용을 입력해 주세요.");
    if (!text) return;
    let next: Live = { content: text, label: `${idol.name}이(가) 댓글을 쓰고 있어요`, photo: false, text: "", error: "" };
    const show = (change: Partial<Live>) => setLive((next = { ...next, ...change }));
    show({});
    setContent("");
    setBusy(true);
    try {
      for await (const item of streamPost(`/fan/idols/${idol.idol_id}/posts/stream`, { content: text })) {
        if (item.event === "status") {
          show({ label: item.data.message, photo: item.data.tool === "send_photo", text: "" });
        } else if (item.event === "text") {
          show({ text: next.text + item.data.text });
        } else if (item.event === "error") {
          show({ error: item.data.message, text: "" });
        } else {
          show({ label: "댓글이 도착했어요", text: item.data.idol_comment.content });
          if (mounted.current) onDone(item.data.post_id);
        }
      }
    } catch (error) {
      show({ error: (error as Error).message, text: "" });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card composer">
      <div className="post-meta">
        <span className="avatar">{nickname.slice(0, 1)}</span>
        <strong>팬 글 남기기</strong>
      </div>
      <form onSubmit={submit}>
        <textarea
          aria-label="게시글 내용"
          placeholder={`${idol.name}에게 하고 싶은 이야기를 남겨 주세요`}
          value={content}
          onChange={(event) => setContent(event.target.value)}
        />
        <div className="row between">
          <small className="muted">사진을 부탁하면 아이돌이 댓글에 첨부해요.</small>
          <button className="primary" disabled={busy}>게시하기</button>
        </div>
      </form>
      {warning && <p className="alert">{warning}</p>}
      {live && (
        <div aria-live="polite">
          <p className="content">{live.content}</p>
          <div className={`status ${live.error ? "failed" : ""}`}>
            {busy && !live.error && <span className="spinner" />}
            {live.error ? "댓글을 받지 못했어요" : live.label}
            {busy && live.photo && <small>1분쯤 걸려요. 그동안 이 화면을 새로 고치거나 벗어나지 마세요.</small>}
          </div>
          {live.text && <div className="feed-comment"><strong>{idol.name}</strong><p className="content">{live.text}</p></div>}
          {live.error && <p className="alert">{live.error}</p>}
        </div>
      )}
    </section>
  );
}
