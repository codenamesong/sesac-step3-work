import type { NextRequest } from "next/server";

// 브라우저의 /api/* 요청을 FastAPI 로 그대로 넘깁니다.
// next.config 의 rewrites 는 30초가 지나면 끊겨서, 사진을 그리는 요청에는 쓸 수 없습니다.
const API = process.env.IDOL_API_URL ?? "http://127.0.0.1:8000";

async function forward(request: NextRequest) {
  const path = request.nextUrl.pathname.replace(/^\/api/, "") + request.nextUrl.search;
  const headers = new Headers();
  for (const name of ["authorization", "content-type"]) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  let upstream: Response;
  try {
    upstream = await fetch(API + path, {
      method: request.method,
      headers,
      body: request.method === "GET" ? undefined : await request.text(),
      cache: "no-store",
    });
  } catch {
    return Response.json({ detail: "API 서버에 연결할 수 없습니다. 서버가 켜져 있는지 확인해 주세요" }, { status: 502 });
  }
  const type = upstream.headers.get("content-type") ?? "application/json";
  const reply = new Headers({ "content-type": type });
  if (type.startsWith("text/event-stream")) reply.set("cache-control", "no-cache, no-transform");
  return new Response(upstream.status === 204 ? null : upstream.body, { status: upstream.status, headers: reply });
}

export { forward as GET, forward as POST, forward as DELETE };
