const BASE = import.meta.env.VITE_API_URL || "/api";

export async function predict(blob, { conf = 0.25, iou = 0.45, identify = false } = {}) {
  const form = new FormData();
  form.append("file", blob, "image.jpg");
  const t0 = performance.now();
  const res = await fetch(`${BASE}/predict?conf=${conf}&iou=${iou}&identify=${identify}`, { method: "POST", body: form });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Request failed (${res.status})`);
  }
  const data = await res.json();
  return { ...data, client_ms: Math.round(performance.now() - t0) };
}

export async function getHealth() {
  const res = await fetch(`${BASE}/health`);
  return res.json();
}

export async function getMetadata() {
  const res = await fetch(`${BASE}/model/metadata`);
  return res.ok ? res.json() : null;
}

export async function visualize(blob, { conf = 0.25, identify = false } = {}) {
  const form = new FormData();
  form.append("file", blob, "image.jpg");
  const res = await fetch(`${BASE}/predict/visualize?conf=${conf}&identify=${identify}`, { method: "POST", body: form });
  if (!res.ok) throw new Error("Could not render annotated image");
  return res.blob();
}
