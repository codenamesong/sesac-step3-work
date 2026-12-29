"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import CommentView from "@/components/CommentView";
import ConfirmDialog from "@/components/ConfirmDialog";
import { useSession } from "@/components/Session";
import { api, media, when, type Comment, type Idol, type Post } from "@/lib/api";

export default function PostDetail() {
  const { idolId, postId } = useParams<{ idolId: string; postId: string }>();
  const { user } = useSession();
  const router = useRouter();
  const [idol, setIdol] = useState<Idol | null>(null);
  const [post, setPost] = useState<Post | null>(null);
  const [comments, setComments] = useState<Comment[]>([]);
  const [replyTo, setReplyTo] = useState<number | null>(null);
  const [content, setContent] = useState("");
  const [busy, setBusy] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const { posts } = await api<{ posts: Post[] }>("GET", `/idols/${idolId}/posts`);
      const found = posts.find((item) => item.post_id === Number(postId));
      if (!found) return setError("게시글을 찾을 수 없습니다.");
      setPost(found);
      setIdol(await api<Idol>("GET", `/idols/${idolId}`));
      setComments((await api<{ comments: Comment[] }>("GET", `/posts/${postId}/comments`)).comments);
    } catch (e) {
      setError((e as Error).message);
    }
  }, [idolId, postId]);

  useEffect(() => { load(); }, [load]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!content.trim()) return setError("댓글을 입력해 주세요.");
    setError("");
    setBusy(true);
    try {
      await api("POST", `/posts/${postId}/comments`, { content, parent_comment_id: replyTo });
      setContent("");
      setReplyTo(null);
      await load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  if (!post || !idol || !user) return error ? <p className="alert">{error}</p> : <p className="muted">불러오는 중…</p>;

  const names = [post.author_nickname, ...comments.filter((c) => c.author_type === "fan").map((c) => c.author_name)];
  const form = (
    <form onSubmit={submit} className="comment-form">
      {replyTo !== null && (
        <div className="row between">
          <small className="muted">↳ {comments.find((c) => c.comment_id === replyTo)?.author_name}에게 답글</small>
          <button type="button" onClick={() => setReplyTo(null)}>답글 취소</button>
        </div>
      )}
      <textarea aria-label="댓글" placeholder="댓글을 입력해 주세요" value={content} onChange={(e) => setContent(e.target.value)} />
      <button className="primary" disabled={busy}>{replyTo === null ? "댓글 등록" : "답글 등록"}</button>
      {busy && <p className="status"><span className="spinner" />아이돌 답글을 기다리고 있어요. 사진은 1분쯤 걸려요.</p>}
      {error && <p className="alert">{error}</p>}
    </form>
  );

  const thread = (parent: number | null, depth: number): React.ReactNode =>
    comments.filter((c) => c.parent_comment_id === parent).map((comment) => (
      <div key={comment.comment_id}>
        <div className="comment" style={{ marginLeft: `${Math.min(depth, 2) * 2}rem` }}>
          <CommentView comment={comment} idol={idol} names={names} />
          {comment.photo_url && <img className="photo" src={media(comment.photo_url)} alt={`${idol.name} 사진`} />}
          <div><button onClick={() => setReplyTo(comment.comment_id)}>답글 달기</button></div>
        </div>
        {replyTo === comment.comment_id && form}
        {thread(comment.comment_id, depth + 1)}
      </div>
    ));

  return (
    <div className="detail">
      <div className="row between">
        <Link href={`/idols/${idolId}`} className="button">‹ {idol.name}의 스페이스</Link>
        {post.author_user_id === user.user_id && (
          <button aria-label="게시물 삭제" onClick={() => setDeleting(true)}>⋯</button>
        )}
      </div>
      <article className="card">
        <div className="post-meta">
          <span className="avatar">{post.author_nickname.slice(0, 1)}</span>
          <span><strong>{post.author_nickname}</strong><br /><small className="muted">{when(post.created_at)}</small></span>
        </div>
        <p className="content large">{post.content}</p>
        <small className="muted">댓글 {comments.length}개</small>
      </article>
      <h3>댓글 {comments.length}개</h3>
      {comments.length === 0 && <p className="info">아직 댓글이 없어요. 첫 댓글을 남겨 주세요.</p>}
      {thread(null, 0)}
      {replyTo === null && <><hr />{form}</>}
      {deleting && (
        <ConfirmDialog
          title="게시물을 삭제할까요?"
          body="게시물과 댓글이 삭제되며 되돌릴 수 없어요. 사진 파일은 보관합니다."
          onClose={() => setDeleting(false)}
          onConfirm={async () => {
            await api("DELETE", `/fan/posts/${post.post_id}`);
            router.replace(`/idols/${idolId}`);
          }}
        />
      )}
    </div>
  );
}
