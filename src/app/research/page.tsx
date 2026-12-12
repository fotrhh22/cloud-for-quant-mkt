import Explorer from '@/components/explorer';
import { getDirectory } from '@/lib/catalog';
export const dynamic='force-dynamic';
export default async function ResearchPage(){return <Explorer {...await getDirectory()} initialMode="research"/>;}
