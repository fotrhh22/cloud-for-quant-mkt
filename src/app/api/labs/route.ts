import { getLabs } from '@/lib/labs';
import { cachedPublicJson } from '@/lib/public-cache';
export const dynamic='force-dynamic';
export async function GET(request:Request){return cachedPublicJson(request,'labs-v1',getLabs,600);}
