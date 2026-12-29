"use client";

import { useEffect, useRef, useState } from "react";

export default function ConfirmDialog({ title, body, onConfirm, onClose }: {
  title: string;
  body: string;
  onConfirm: () => Promise<void>;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!ref.current?.open) ref.current?.showModal();
  }, []);

  return (
    <dialog ref={ref} onClose={onClose}>
      <h3>{title}</h3>
      <p>{body}</p>
      {error && <p className="alert">{error}</p>}
      <div className="row end">
        <button onClick={onClose}>취소</button>
        <button className="danger" onClick={() => onConfirm().then(onClose, (e) => setError(e.message))}>삭제</button>
      </div>
    </dialog>
  );
}
