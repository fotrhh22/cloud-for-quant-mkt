import { getResearchMetadata } from '@/lib/research';
import { cachedPublicJson } from '@/lib/public-cache';
export const dynamic='force-dynamic';
export async function GET(request:Request){return cachedPublicJson(request,'research-options',getResearchMetadata,600);}
