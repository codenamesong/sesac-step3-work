"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import CommentView from "@/components/CommentView";
import Composer from "@/components/Composer";
import ConfirmDialog from "@/components/ConfirmDialog";
import { useSession } from "@/components/Session";
import { api, media, when, type Comment, type Idol, type Memory, type Post, type Schedule } from "@/lib/api";

const TABS = ["팬 게시글", "일정", "내 메모"] as const;
type Feed = Post & { comments: Comment[] };

export default function IdolSpace() {
  const { idolId } = useParams<{ idolId: string }>();
  const { user } = useSession();
  const router = useRouter();
  const [idol, setIdol] = useState<Idol | null>(null);
  const [tab, setTab] = useState<(typeof TABS)[number]>("팬 게시글");
  const [posts, setPosts] = useState<Post[]>([]);
  const [shown, setShown] = useState<Feed[]>([]);
  const [older, setOlder] = useState(false);
  const [schedules, setSchedules] = useState<Schedule[]>([]);
  const [memories, setMemories] = useState<Memory[]>([]);
  const [deleting, setDeleting] = useState<{ kind: "post" | "memory"; id: number } | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      setIdol(await api<Idol>("GET", `/idols/${idolId}`));
      setPosts((await api<{ posts: Post[] }>("GET", `/idols/${idolId}/posts`)).posts);
      setSchedules((await api<{ schedules: Schedule[] }>("GET", `/idols/${idolId}/schedules`)).schedules);
      setMemories((await api<{ memories: Memory[] }>("GET", `/fan/idols/${idolId}/memories`)).memories);
    } catch (e) {
      setError((e as Error).message);
    }
  }, [idolId]);

  useEffect(() => { load(); }, [load, tab]);

  // 보이는 글의 댓글만 불러옵니다.
  useEffect(() => {
    let stale = false;
    Promise.all(
      (older ? posts : posts.slice(0, 1)).map(async (post) => ({
        ...post,
        comments: (await api<{ comments: Comment[] }>("GET", `/posts/${post.post_id}/comments`)).comments,
      })),
    ).then((items) => { if (!stale) setShown(items); }, (e) => setError(e.message));
    return () => { stale = true; };
  }, [posts, older]);

  if (error) return <p className="alert">{error}</p>;
  if (!idol || !user) return <p className="muted">불러오는 중…</p>;

  return (
    <div className="wide">
      <section className="hero">
        <div>
          <div className="hero-name">{idol.name}</div>
          <div className="hero-subtitle">{idol.world}</div>
          <Link href="/" className="button">다른 아이돌 선택</Link>
        </div>
        <img src={media(idol.image_url)} alt={idol.name} />
      </section>
      <nav className="tabs">
        {TABS.map((name) => (
          <button key={name} className={tab === name ? "active" : ""} onClick={() => setTab(name)}>{name}</button>
        ))}
      </nav>

      {/* 댓글을 받는 중에 탭을 옮겨도 끊기지 않도록 숨기기만 합니다. */}
      <div className="feed" hidden={tab !== "팬 게시글"}>
        <Composer idol={idol} nickname={user.nickname} onDone={(id) => router.push(`/idols/${idolId}/posts/${id}`)} />
        <h3>팬 게시글 <span className="muted">{posts.length}</span></h3>
        {posts.length === 0 && <p className="info">아직 게시글이 없어요. 첫 글을 남겨 주세요.</p>}
        {shown.map((post) => {
          const comment = post.comments.find((item) => item.author_type === "idol") ?? post.comments[0];
          const names = [post.author_nickname, ...post.comments.filter((c) => c.author_type === "fan").map((c) => c.author_name)];
          return (
            <article key={post.post_id} className="card">
              <div className="row between">
                <div className="post-meta">
                  <span className="avatar">{post.author_nickname.slice(0, 1)}</span>
                  <span><strong>{post.author_nickname}</strong><br /><small className="muted">{when(post.created_at)}</small></span>
                </div>
                {post.author_user_id === user.user_id && (
                  <button aria-label="게시물 삭제" onClick={() => setDeleting({ kind: "post", id: post.post_id })}>⋯</button>
                )}
              </div>
              <p className="content">{post.content.length > 180 ? `${post.content.slice(0, 180)}…` : post.content}</p>
              <Link href={`/idols/${idolId}/posts/${post.post_id}`} className="button">💬 댓글 {post.comments.length}</Link>
              {comment && (
                <div className="feed-comment">
                  <CommentView comment={comment} idol={idol} names={names} />
                  {comment.photo_url && <small className="muted">📷 사진 포함</small>}
                </div>
              )}
            </article>
          );
        })}
        {posts.length > 1 && (
          <button onClick={() => setOlder(!older)}>{older ? "이전 글 접기" : `이전 글 ${posts.length - 1}개 더 보기`}</button>
        )}
      </div>

      {tab === "일정" && (
        <div className="feed">
          <h3>{idol.name}의 일정</h3>
          {schedules.length === 0 && <p className="info">등록된 일정이 없어요.</p>}
          {schedules.map((item) => (
            <div key={item.schedule_id} className="card">
              <small className="muted">{item.kind}</small>
              <div><strong>{item.title}</strong> · {when(item.starts_at)}</div>
            </div>
          ))}
        </div>
      )}

      {tab === "내 메모" && (
        <div className="feed">
          <h3>{idol.name}이 기억하는 나</h3>
          {memories.length === 0 && <p className="info">아직 메모가 없어요.</p>}
          {memories.map((item) => (
            <div key={item.memory_id} className="card">
              <p className="content">{item.content}</p>
              <small className="muted">{when(item.created_at)}</small>
              <div><button onClick={() => setDeleting({ kind: "memory", id: item.memory_id })}>메모 지우기</button></div>
            </div>
          ))}
        </div>
      )}

      {deleting && (
        <ConfirmDialog
          title={deleting.kind === "post" ? "게시물을 삭제할까요?" : "메모를 삭제할까요?"}
          body={deleting.kind === "post" ? "게시물과 댓글이 삭제되며 되돌릴 수 없어요. 사진 파일은 보관합니다." : "삭제한 메모는 되돌릴 수 없어요."}
          onClose={() => setDeleting(null)}
          onConfirm={async () => {
            await api("DELETE", deleting.kind === "post" ? `/fan/posts/${deleting.id}` : `/fan/memories/${deleting.id}`);
            await load();
          }}
        />
      )}
    </div>
  );
}
