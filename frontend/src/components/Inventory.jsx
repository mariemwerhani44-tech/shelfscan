import { SPINE_COLORS } from "./BoundingBoxCanvas.jsx";

const q = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;

export function toCsv(detections) {
  const rows = detections.map((d) =>
    [d.id + 1, q(d.title), q(d.authors.join("; ")), d.year ?? "", q(d.isbn), q(d.text), d.confidence.toFixed(3), d.match_score ?? ""].join(",")
  );
  return ["n,title,authors,year,isbn,ocr_text,detection_confidence,match_score", ...rows].join("\n");
}

function Row({ d, hot, onHover }) {
  const matched = Boolean(d.title);
  return (
    <li className={hot ? "hot" : ""} onMouseEnter={() => onHover(d.id)} onMouseLeave={() => onHover(null)}>
      <i style={{ background: SPINE_COLORS[d.id % SPINE_COLORS.length] }} />
      {d.cover_url ? <img src={d.cover_url} alt="" loading="lazy" className="cover" /> : <span className="cover blank" />}
      <div className="info">
        <span className="title">{matched ? d.title : d.text || `Spine ${d.id + 1}`}</span>
        <span className="sub">
          {matched
            ? [d.authors.join(", "), d.year, d.isbn && `ISBN ${d.isbn}`].filter(Boolean).join(" · ")
            : d.text
              ? "No match found. Showing the text read from the spine."
              : "Could not read this spine."}
        </span>
      </div>
      <em title="Detection confidence">{(d.confidence * 100).toFixed(0)}%</em>
    </li>
  );
}

export default function Inventory({ detections, hoveredId, onHover }) {
  const download = () => {
    const url = URL.createObjectURL(new Blob([toCsv(detections)], { type: "text/csv" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = "shelf-inventory.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="inventory">
      <div className="row between">
        <h2>Inventory</h2>
        <button className="ghost" onClick={download} disabled={!detections.length}>Export CSV</button>
      </div>
      {!detections.length ? (
        <p className="empty">Scan a shelf to list the books found.</p>
      ) : (
        <ul>
          {detections.map((d) => (
            <Row key={d.id} d={d} hot={hoveredId === d.id} onHover={onHover} />
          ))}
        </ul>
      )}
    </div>
  );
}
