import { useState } from "react";
import { createRoot } from "react-dom/client";
import NeedsForm from "./index";

const rows = [
  { id: "kit-a", warehouse_id: "WH-A", item_name: "Medical Kit", stock: 20, reserve: 50 },
  { id: "kit-b", warehouse_id: "WH-B", item_name: "Medical Kit", stock: 150, reserve: 40 },
];

function Preview() {
  const [result, setResult] = useState<{ target: number; shortage: number } | null>(null);
  return <NeedsForm rows={new URLSearchParams(location.search).has("empty") ? [] : rows} result={result} onChange={() => setResult(null)}
    onEstimate={(id, usage, days) => {
      const row = rows.find(item => item.id === id);
      if (!row) return;
      const target = row.reserve + Math.ceil(usage * days);
      setResult({ target, shortage: Math.max(0, target - row.stock) });
    }}
  />;
}

createRoot(document.getElementById("root")!).render(<Preview/>);
