import { useRef, useState } from "react";

const SAMPLES = ["shelf1.jpg", "shelf2.jpg", "shelf3.jpg"];

export default function Dropzone({ onImage, disabled }) {
  const input = useRef(null);
  const [over, setOver] = useState(false);
  const [missing, setMissing] = useState({});

  const handleFiles = (files) => {
    const f = files?.[0];
    if (f) onImage(f, f.name);
  };

  const loadSample = async (name) => {
    const blob = await (await fetch(`/samples/${name}`)).blob();
    onImage(blob, name);
  };

  return (
    <div>
      <div
        className={`dropzone ${over ? "over" : ""}`}
        onDragOver={(e) => { e.preventDefault(); setOver(true); }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); handleFiles(e.dataTransfer.files); }}
        onClick={() => input.current.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => e.key === "Enter" && input.current.click()}
        aria-disabled={disabled}
      >
        <strong>Drop a shelf photo here</strong>
        <span>or click to choose a file</span>
        <input ref={input} type="file" accept="image/*" hidden onChange={(e) => handleFiles(e.target.files)} />
      </div>
      <div className="samples">
        {SAMPLES.filter((s) => !missing[s]).map((s) => (
          <button key={s} className="sample" onClick={() => loadSample(s)} disabled={disabled} title={`Scan ${s}`}>
            <img src={`/samples/${s}`} alt={`Example ${s}`} onError={() => setMissing((m) => ({ ...m, [s]: true }))} />
          </button>
        ))}
      </div>
    </div>
  );
}
