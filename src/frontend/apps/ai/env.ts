export const env = {
  ...import.meta.env,
  ...(typeof window !== 'undefined' ? window.env : {}),
} as ImportMetaEnv & Record<string, string | null | undefined>;
