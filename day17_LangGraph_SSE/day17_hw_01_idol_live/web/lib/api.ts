export type Idol = { idol_id: number; name: string; image_url: string; world?: string };
export type User = { user_id: number; nickname: string; role: "fan" | "manager" };
export type Post = {
  post_id: number;
  author_user_id: number;
  author_nickname: string;
  content: string;
  created_at: string;
};
export type Comment = {
  comment_id: number;
  author_type: "fan" | "idol";
  author_name: string;
  content: string;
  photo_url?: string | null;
  parent_comment_id: number | null;
};
export type Schedule = { schedule_id: number; title: string; kind: string; starts_at: string };
export type Memory = { memory_id: number; content: string; created_at: string };

const COOKIE = "idol_token";

export function getToken() {
  return document.cookie.match(new RegExp(`(?:^|; )${COOKIE}=([^;]+)`))?.[1] ?? null;
}

export function setToken(token: string | null) {
  document.cookie = `${COOKIE}=${token ?? ""}; max-age=${token ? 24 * 60 * 60 : 0}; path=/; SameSite=Strict`;
}

export class ApiError extends Error {
  constructor(message: string, public status?: number) {
    super(message);
  }
}

export const media = (path: string) => `/api${path}`;
export const when = (text: string) => text.slice(0, 16).replace("T", " ");

async function send(method: string, path: string, body?: unknown) {
  const headers: Record<string, string> = {};
  const token = getToken();
  if (token) headers.authorization = `Bearer ${token}`;
  if (body !== undefined) headers["content-type"] = "application/json";
  const response = await fetch(`/api${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    const detail = await response.json().then((data) => data.detail, () => null);
    // 로그인한 상태에서 401 이면 토큰이 만료된 것이라 로그인 화면으로 보냅니다.
    if (response.status === 401 && token) {
      setToken(null);
      window.location.assign("/login");
    }
    throw new ApiError(typeof detail === "string" ? detail : "입력한 값을 확인해 주세요", response.status);
  }
  return response;
}

export async function api<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await send(method, path, body);
  return (response.status === 204 ? undefined : await response.json()) as T;
}

export type StreamEvent =
  | { event: "status"; data: { tool: string; message: string } }
  | { event: "text"; data: { text: string } }
  | { event: "done"; data: { post_id: number; idol_comment: { content: string } } }
  | { event: "error"; data: { message: string } };

/** EventSource 는 POST 와 인증 헤더를 못 써서 응답을 직접 읽습니다. done 이나 error 에서 끝납니다. */
export async function* streamPost(path: string, body: unknown): AsyncGenerator<StreamEvent> {
  const response = await send("POST", path, body);
  const reader = response.body!.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true }).replace(/\r/g, "");
    const blocks = buffer.split("\n\n");
    buffer = blocks.pop()!; // 마지막 조각은 아직 덜 온 것일 수 있습니다
    for (const block of blocks) {
      let event = "";
      let data = "";
      for (const line of block.split("\n")) {
        if (line.startsWith("event:")) event = line.slice(6).trim();
        else if (line.startsWith("data:")) data += line.slice(5).trim();
      }
      if (!event || !data) continue; // ':' 로 시작하는 연결 유지용 줄
      yield { event, data: JSON.parse(data) } as StreamEvent;
      if (event === "done" || event === "error") return;
    }
  }
  throw new ApiError("아이돌 댓글을 받지 못했습니다. 게시글 목록을 확인한 뒤 다시 시도해 주세요");
}
