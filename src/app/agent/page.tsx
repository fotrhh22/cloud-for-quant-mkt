import Explorer from '@/components/explorer';
import { getDirectory } from '@/lib/catalog';
export const dynamic = 'force-dynamic';
export default async function AgentPage() {
  return <Explorer {...await getDirectory()} initialMode="agent"/>;
}
