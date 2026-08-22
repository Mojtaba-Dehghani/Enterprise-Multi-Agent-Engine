import { StrictMode } from "react";
import { createRoot, Root } from "react-dom/client";
import { RenderAppConfig, default as App } from "./App";

let root: Root | null = null;

export function mount(domNode: HTMLDivElement, config: RenderAppConfig = {}) {
  root = createRoot(domNode);

  root.render(
    <StrictMode>
      <App config={config} />
    </StrictMode>,
  );
}

export function unmount() {
  root?.unmount();
  root = null;
}
