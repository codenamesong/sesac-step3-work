import { media, type Comment, type Idol } from "@/lib/api";

/** 아이돌 댓글에서는 '@닉네임'을 굵게 보여 줍니다. */
function Body({ comment, names }: { comment: Comment; names: string[] }) {
  if (comment.author_type !== "idol" || names.length === 0) return <p className="content">{comment.content}</p>;
  // 긴 이름부터 찾아야 '@별'이 '@별빛'의 앞부분만 굵게 하지 않습니다.
  const pattern = names
    .toSorted((a, b) => b.length - a.length)
    .map((name) => `@${name}`.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))
    .join("|");
  return (
    <p className="content">
      {comment.content.split(new RegExp(`(${pattern})`)).map((part, i) => (i % 2 ? <strong key={i}>{part}</strong> : part))}
    </p>
  );
}

export default function CommentView({ comment, idol, names }: { comment: Comment; idol: Idol; names: string[] }) {
  const isIdol = comment.author_type === "idol";
  return (
    <>
      <div className="post-meta">
        <span className="avatar small">
          {isIdol ? <img src={media(idol.image_url)} alt={idol.name} /> : comment.author_name.slice(0, 1)}
        </span>
        <strong>{comment.author_name}</strong>
        {isIdol && <span className="badge">ARTIST</span>}
      </div>
      <Body comment={comment} names={names} />
    </>
  );
}
