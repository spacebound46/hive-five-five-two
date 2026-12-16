/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_HIVE_MODE?: string;
  readonly VITE_HIVE_API_BASE?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
