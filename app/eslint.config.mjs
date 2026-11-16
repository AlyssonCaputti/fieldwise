import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";
import jest from "eslint-plugin-jest";
import prettier from "eslint-config-prettier/flat";

// Versão enxuta do padrão da empresa: Next + TS + Jest + Prettier.
// Os plugins de JSON/Markdown/CSS ficaram de fora por prazo (ver README).
export default defineConfig([
  ...nextVitals,
  ...nextTs,
  {
    files: ["tests/**/*.test.ts"],
    ...jest.configs["flat/recommended"],
  },
  prettier,
  globalIgnores([".next/**", "out/**", "build/**", "next-env.d.ts", "scripts/mock/**", "public/data/**"]),
]);
