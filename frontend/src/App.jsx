import { useCallback, useEffect, useRef, useState } from "react";
import { getHealth, getMetadata, predict, visualize } from "./services/api.js";
import Dropzone from "./components/Dropzone.jsx";
import WebcamCapture from "./components/WebcamCapture.jsx";
import BoundingBoxCanvas from "./components/BoundingBoxCanvas.jsx";
import Inventory from "./components/Inventory.jsx";

export default function App() {
  const [conf, setConf] = useState(0.25);
  const [identify, setIdentify] = useState(true);
  const [mode, setMode] = useState("upload");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [imageUrl, setImageUrl] = useState(null);
  const [result, setResult] = useState(null);
  const [hovered, setHovered] = useState(null);
  const [health, setHealth] = useState(null);
  const [meta, setMeta] = useState(null);
  const lastBlob = useRef(null);
  const confRef = useRef(conf);
  const identifyRef = useRef(identify);
  confRef.current = conf;
  identifyRef.current = identify;

  useEffect(() => {
    getHealth().then(setHealth).catch(() => setHealth({ status: "unreachable", model_loaded: false }));
    getMetadata().then(setMeta).catch(() => {});
  }, []);

  const run = useCallback(async (blob) => {
    setBusy(true);
    setError("");
    try {
      const data = await predict(blob, { conf: confRef.current, identify: identifyRef.current });
      lastBlob.current = blob;
      setImageUrl((old) => {
        if (old) URL.revokeObjectURL(old);
        return URL.createObjectURL(blob);
      });
      setResult(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }, []);

  const rescan = () => lastBlob.current && run(lastBlob.current);

  const downloadAnnotated = async () => {
    const blob = await visualize(lastBlob.current, { conf, identify });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "shelf-annotated.png";
    a.click();
  };

  const modelBad = health && !health.model_loaded;

  return (
    <div className="app">
      <header>
        <h1>ShelfScan</h1>
        <p>Photograph a bookshelf and get an inventory of every spine.</p>
        <div className={`status ${modelBad ? "bad" : "good"}`}>
          {health ? (modelBad ? "Model not loaded" : `${meta?.architecture || "model"} ready${health.gpu_available ? " on GPU" : ""}`) : "Connecting"}
        </div>
      </header>

      <main>
        <section className="stage">
          {imageUrl && result ? (
            <BoundingBoxCanvas imageUrl={imageUrl} detections={result.detections} hoveredId={hovered} onHover={setHovered} />
          ) : (
            <div className="placeholder">
              <p>Your annotated shelf appears here.</p>
            </div>
          )}
          {result && (
            <div className="stats">
              <div><b>{result.count}</b> spines found</div>
              <div><b>{result.identified}</b> identified</div>
              <div><b>{result.inference_ms}</b> ms model</div>
              <div><b>{result.server_ms}</b> ms server</div>
              {result.ocr_ms > 0 && <div><b>{result.ocr_ms}</b> ms OCR</div>}
              {result.lookup_ms > 0 && <div><b>{result.lookup_ms}</b> ms lookup</div>}
              <div><b>{result.client_ms}</b> ms round trip</div>
            </div>
          )}
          {error && <p className="error" role="alert">{error}</p>}
        </section>

        <aside>
          <div className="tabs">
            <button className={mode === "upload" ? "active" : ""} onClick={() => setMode("upload")}>Photo</button>
            <button className={mode === "webcam" ? "active" : ""} onClick={() => setMode("webcam")}>Camera</button>
          </div>
          {mode === "upload" ? <Dropzone onImage={run} disabled={busy} /> : <WebcamCapture onFrame={run} disabled={busy} />}

          <div className="controls">
            <label>
              Minimum confidence <b>{Math.round(conf * 100)}%</b>
              <input type="range" min="0.05" max="0.95" step="0.05" value={conf} onChange={(e) => setConf(+e.target.value)} onMouseUp={rescan} onKeyUp={rescan} />
            </label>
            <label className="check">
              <input type="checkbox" checked={identify} onChange={(e) => setIdentify(e.target.checked)} /> Identify books: read each spine and look it up online (slower)
            </label>
            <button className="ghost" onClick={downloadAnnotated} disabled={!result}>Download annotated image</button>
          </div>

          <Inventory detections={result?.detections || []} hoveredId={hovered} onHover={setHovered} />
        </aside>
      </main>
    </div>
  );
}
