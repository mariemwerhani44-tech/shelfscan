import { useEffect, useRef, useState } from "react";

export default function WebcamCapture({ onFrame, disabled }) {
  const video = useRef(null);
  const stream = useRef(null);
  const [on, setOn] = useState(false);
  const [live, setLive] = useState(false);
  const [error, setError] = useState("");

  const grab = () =>
    new Promise((resolve) => {
      const v = video.current;
      if (!v || !v.videoWidth) return resolve(null);
      const c = document.createElement("canvas");
      c.width = v.videoWidth;
      c.height = v.videoHeight;
      c.getContext("2d").drawImage(v, 0, 0);
      c.toBlob(resolve, "image/jpeg", 0.9);
    });

  const start = async () => {
    try {
      stream.current = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
      video.current.srcObject = stream.current;
      setOn(true);
      setError("");
    } catch {
      setError("Camera access was blocked. Allow it in the browser address bar.");
    }
  };

  const stop = () => {
    stream.current?.getTracks().forEach((t) => t.stop());
    setOn(false);
    setLive(false);
  };

  useEffect(() => () => stream.current?.getTracks().forEach((t) => t.stop()), []);

  useEffect(() => {
    if (!live) return undefined;
    let busy = false;
    const id = setInterval(async () => {
      if (busy) return;
      busy = true;
      const blob = await grab();
      if (blob) await onFrame(blob);
      busy = false;
    }, 1200);
    return () => clearInterval(id);
  }, [live, onFrame]);

  return (
    <div className="webcam">
      <video ref={video} autoPlay playsInline muted className={on ? "" : "hidden"} />
      {error && <p className="error">{error}</p>}
      <div className="row">
        {!on ? (
          <button onClick={start}>Start camera</button>
        ) : (
          <>
            <button disabled={disabled || live} onClick={async () => { const b = await grab(); if (b) onFrame(b); }}>Scan frame</button>
            <button className={live ? "active" : ""} onClick={() => setLive((l) => !l)}>{live ? "Stop live scan" : "Live scan"}</button>
            <button className="ghost" onClick={stop}>Turn off</button>
          </>
        )}
      </div>
    </div>
  );
}
