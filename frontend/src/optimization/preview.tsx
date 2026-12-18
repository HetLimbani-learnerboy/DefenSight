import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { OptimizationPreview } from "./index";

createRoot(document.getElementById("root")!).render(<StrictMode><OptimizationPreview /></StrictMode>);
