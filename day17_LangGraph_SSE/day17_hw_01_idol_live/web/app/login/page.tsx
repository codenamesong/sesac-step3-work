"use client";

import { useState } from "react";
import { useSession } from "@/components/Session";
import { api } from "@/lib/api";

export default function Login() {
  const { login } = useSession();
  const [signup, setSignup] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = Object.fromEntries(new FormData(event.currentTarget));
    setError("");
    try {
      if (signup) await api("POST", "/auth/signup", form);
      const { access_token } = await api<{ access_token: string }>("POST", "/auth/login", {
        username: form.username,
        password: form.password,
      });
      await login(access_token);
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <section className="card auth">
      <h2>로그인</h2>
      <div className="tabs">
        <button className={signup ? "" : "active"} onClick={() => setSignup(false)}>로그인</button>
        <button className={signup ? "active" : ""} onClick={() => setSignup(true)}>회원가입</button>
      </div>
      <form key={String(signup)} onSubmit={submit}>
        <label>{signup ? "새 아이디" : "아이디"}<input name="username" autoComplete="username" /></label>
        {signup && <label>닉네임<input name="nickname" /></label>}
        <label>{signup ? "새 비밀번호" : "비밀번호"}<input name="password" type="password" autoComplete={signup ? "new-password" : "current-password"} /></label>
        <button className="primary block">{signup ? "팬 가입하기" : "로그인"}</button>
      </form>
      {error && <p className="alert">{error}</p>}
    </section>
  );
}
