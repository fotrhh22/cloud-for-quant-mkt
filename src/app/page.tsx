import Explorer from '@/components/explorer';
import { getDirectory } from '@/lib/catalog';
export const dynamic='force-dynamic';
export default async function Home(){
 const directory=await getDirectory();
 return <Explorer {...directory}/>;
}
