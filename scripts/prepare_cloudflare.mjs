import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import nextEnv from '@next/env';
const { loadEnvConfig } = nextEnv;

if (process.argv.includes('--local')) {
  // Wrangler local secrets are separate from the deployable bundle.
  // Preserve a user's existing local override rather than replacing it.
  if (!existsSync('.dev.vars')) {
    loadEnvConfig(process.cwd());
    if (!process.env.DATABASE_URL) throw new Error('DATABASE_URL is needed in .env.local for local Workers preview');
    writeFileSync('.dev.vars', `NEXTJS_ENV=development\nDATABASE_URL=${JSON.stringify(process.env.DATABASE_URL)}\n`, { mode: 0o600 });
  }
  console.log('Local Workers secrets ready (.dev.vars; ignored by Git).');
} else {
  const envFile = '.open-next/cloudflare/next-env.mjs';
  if (!existsSync(envFile)) throw new Error('Run the OpenNext build first');
  // OpenNext compiles all local .env files into this server module by default.
  // This app reads its configuration at request time; production uses Worker
  // secrets, while local preview uses .dev.vars. Do not ship local API keys.
  writeFileSync(envFile, 'export const production = {};\nexport const development = {};\nexport const test = {};\n');
  if (!readFileSync(envFile, 'utf8').includes('production = {}')) throw new Error('Environment cleanup failed');
  console.log('Worker configured to use runtime secrets; local .env values removed from bundle.');
}
