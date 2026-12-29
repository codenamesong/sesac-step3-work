"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, useContext, useEffect, useState } from "react";
import { api, getToken, setToken, type User } from "@/lib/api";

const Context = createContext<{ user: User | null; login: (token: string) => Promise<void> }>({
  user: null,
  login: async () => {},
});
export const useSession = () => useContext(Context);

export default function Session({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const path = usePathname();
  // undefined 는 아직 확인 중. 쿠키는 브라우저에만 있어서 화면이 뜬 뒤에 읽습니다.
  const [user, setUser] = useState<User | null | undefined>(undefined);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!getToken()) setUser(null);
    else api<User>("GET", "/auth/me").then(setUser, (e) => setError(e.message));
  }, []);

  // 역할에 맞지 않는 화면이면 옮깁니다.
  const target =
    user === undefined ? null
    : user === null ? (path === "/login" ? null : "/login")
    : user.role === "manager" ? (path === "/manager" ? null : "/manager")
    : path === "/login" || path === "/manager" ? "/" : null;

  useEffect(() => {
    if (target) router.replace(target);
  }, [target, router]);

  async function login(token: string) {
    setToken(token);
    setUser(await api<User>("GET", "/auth/me"));
  }

  function logout() {
    setToken(null);
    setUser(null);
  }

  return (
    <Context.Provider value={{ user: user ?? null, login }}>
      <header className="header">
        <Link href="/" className="brand"><span className="brand-mark">✦</span> IDOL SPACE</Link>
        {user && (
          <div className="header-actions">
            <span className="header-user">{user.nickname} 님</span>
            <button onClick={logout}>로그아웃</button>
          </div>
        )}
      </header>
      <main>
        {error ? <p className="alert">{error}</p> : user === undefined || target ? <p className="muted">불러오는 중…</p> : children}
      </main>
      <footer>© 2026 IDOL SPACE</footer>
    </Context.Provider>
  );
}
