import Explorer from '@/components/explorer';
import { getDirectory } from '@/lib/catalog';
import { notFound } from 'next/navigation';
export const dynamic='force-dynamic';
export default async function FacultyPage({params}:{params:Promise<{id:string}>}){
 const {id}=await params;const directory=await getDirectory();
 if(!directory.faculty.some(f=>f.id===id))notFound();
 return <Explorer {...directory} initialFacultyId={id}/>;
}
