export const API_CONFIG = {
  BASE_URL: (import.meta.env.VITE_API_BASE_URL || '').replace(/\/+$/, ''),
  TIMEOUT_MS: 60_000,
};
