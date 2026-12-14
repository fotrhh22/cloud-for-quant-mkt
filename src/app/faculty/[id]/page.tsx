import Explorer from '@/components/explorer';
import { getFacultyCards } from '@/lib/catalog';
import { universities } from '@/lib/universities';
import { notFound } from 'next/navigation';
export const dynamic='force-dynamic';
export default async function FacultyPage({params}:{params:Promise<{id:string}>}){
 const {id:rawId}=await params;const id=rawId.toLowerCase();if(!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(id))notFound();
 const faculty=await getFacultyCards({ids:[id]});
 if(!faculty.some(f=>f.id===id))notFound();
 return <Explorer universities={universities} faculty={faculty} initialFacultyId={id}/>;
}
