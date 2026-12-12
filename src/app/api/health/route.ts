import { neon } from '@neondatabase/serverless';

export const dynamic = 'force-dynamic';
const headers = { 'Cache-Control': 'no-store' };
const reply = (status: string, ok = false) => Response.json({ ok, status }, { status: ok ? 200 : 503, headers });

// Report categories only: never return credentials, hosts, or raw driver errors.
export async function GET() {
  const connection = process.env.DATABASE_URL;
  if (!connection) return reply('missing_database_url');
  try {
    const parsed = new URL(connection);
    if (!['postgres:', 'postgresql:'].includes(parsed.protocol) || !parsed.hostname || !parsed.username || !parsed.password || parsed.pathname.length < 2) {
      return reply('invalid_database_url');
    }
  } catch {
    return reply('invalid_database_url');
  }
  try {
    const sql = neon(connection);
    const tables = await sql`SELECT to_regclass('quant_mkt.directory_universities') IS NOT NULL AS universities, to_regclass('quant_mkt.directory_faculty_records') IS NOT NULL AS faculty, to_regclass('quant_mkt.universities') IS NOT NULL AS base_universities, to_regclass('quant_mkt.journal_articles') IS NOT NULL AS research`;
    if (!tables[0].universities || !tables[0].faculty || !tables[0].base_universities) return reply('missing_directory_tables');
    const counts = await sql`SELECT EXISTS(SELECT 1 FROM quant_mkt.directory_universities) AS universities, EXISTS(SELECT 1 FROM quant_mkt.directory_faculty_records) AS faculty`;
    if (!counts[0].universities || !counts[0].faculty) return reply('empty_directory');
    if (!tables[0].research) return reply('missing_research_table');
    return reply('ready', true);
  } catch (error) {
    const code = error && typeof error === 'object' && 'code' in error ? String(error.code) : '';
    if (code === '28P01' || code === '28000') return reply('database_authentication_failed');
    if (code === '42501') return reply('database_permission_denied');
    return reply('database_connection_failed');
  }
}
