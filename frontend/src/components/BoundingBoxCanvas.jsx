import { useEffect, useRef } from "react";

export const SPINE_COLORS = ["#2d7de9", "#3cb44b", "#e67828", "#aa46be", "#28bec8", "#dc3c5a", "#c9a227", "#5b6b7a"];

export default function BoundingBoxCanvas({ imageUrl, detections, hoveredId, onHover }) {
  const canvas = useRef(null);
  const img = useRef(new Image());

  useEffect(() => {
    const c = canvas.current;
    const ctx = c.getContext("2d");
    const draw = () => {
      c.width = img.current.naturalWidth;
      c.height = img.current.naturalHeight;
      ctx.drawImage(img.current, 0, 0);
      const lw = Math.max(2, c.width / 400);
      detections.forEach((d) => {
        const { x1, y1, x2, y2 } = d.box;
        const color = SPINE_COLORS[d.id % SPINE_COLORS.length];
        const hot = hoveredId === d.id;
        ctx.lineWidth = hot ? lw * 2 : lw;
        ctx.strokeStyle = color;
        ctx.fillStyle = hot ? `${color}66` : `${color}22`;
        ctx.fillRect(x1, y1, x2 - x1, y2 - y1);
        ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);
        if (hot) {
          const label = d.text || `${d.label} ${(d.confidence * 100).toFixed(0)}%`;
          ctx.font = `${Math.max(14, c.width / 50)}px sans-serif`;
          const w = ctx.measureText(label).width + 10;
          ctx.fillStyle = color;
          ctx.fillRect(x1, Math.max(0, y1 - 24), w, 24);
          ctx.fillStyle = "#fff";
          ctx.fillText(label, x1 + 5, Math.max(17, y1 - 6));
        }
      });
    };
    img.current.onload = draw;
    if (img.current.src !== imageUrl) img.current.src = imageUrl;
    else if (img.current.complete) draw();
  }, [imageUrl, detections, hoveredId]);

  const onMove = (e) => {
    const c = canvas.current;
    const r = c.getBoundingClientRect();
    const x = ((e.clientX - r.left) / r.width) * c.width;
    const y = ((e.clientY - r.top) / r.height) * c.height;
    const hit = detections.find((d) => x >= d.box.x1 && x <= d.box.x2 && y >= d.box.y1 && y <= d.box.y2);
    onHover(hit ? hit.id : null);
  };

  return <canvas ref={canvas} className="stage-canvas" onMouseMove={onMove} onMouseLeave={() => onHover(null)} />;
}
