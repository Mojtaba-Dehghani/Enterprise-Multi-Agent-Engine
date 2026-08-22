/// <reference types="vite/client" />

/* eslint-disable @typescript-eslint/naming-convention -- augments global Window */
interface Window {
  env: Record<string, string | null | undefined>;
}
