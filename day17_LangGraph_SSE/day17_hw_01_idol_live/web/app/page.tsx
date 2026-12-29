"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, media, type Idol } from "@/lib/api";

export default function Home() {
  const [idols, setIdols] = useState<Idol[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api<{ idols: Idol[] }>("GET", "/idols").then((data) => setIdols(data.idols), (e) => setError(e.message));
  }, []);

  return (
    <div className="wide">
      <h1>아티스트</h1>
      {error && <p className="alert">{error}</p>}
      <div className="picker">
        {idols.map((idol) => (
          <Link key={idol.idol_id} href={`/idols/${idol.idol_id}`} className="card choice">
            <img src={media(idol.image_url)} alt="" />
            <span>
              <strong>{idol.name}</strong>
              <small className="muted">스페이스 보기 →</small>
            </span>
          </Link>
        ))}
      </div>
    </div>
  );
}
