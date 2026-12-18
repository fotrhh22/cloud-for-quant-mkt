import 'server-only';
import { neon } from '@neondatabase/serverless';
import type { Lab, LabsData } from './labs-types';

export async function getLabs():Promise<LabsData>{
 const url=process.env.DATABASE_URL;if(!url)throw new Error('Directory database is not configured');
 const sql=neon(url,{fetchOptions:{signal:AbortSignal.timeout(12000)}});
 const rows=await sql`SELECT o.id::text,o.name,du.payload->>'id' AS university_id,o.category,o.website_url,o.description_en,o.university_relationship,
 COALESCE((SELECT jsonb_agg(jsonb_build_object('id',m.faculty_id::text,'roles',m.roles) ORDER BY f.payload->>'name') FROM quant_mkt.research_organization_faculty m JOIN quant_mkt.directory_faculty_records f ON f.faculty_id=m.faculty_id WHERE m.organization_id=o.id),'[]'::jsonb) AS faculty
 FROM quant_mkt.research_organizations o JOIN quant_mkt.directory_universities du ON du.university_id=o.university_id
 WHERE o.is_active AND o.catalog_key='curated_labs' ORDER BY du.scope_order,o.name`;
 return{items:rows.map(r=>({id:r.id,name:r.name,universityId:r.university_id,category:r.category as Lab['category'],websiteUrl:r.website_url,description:r.description_en,externalAffiliation:r.university_relationship==='faculty_affiliated_external_organization',faculty:r.faculty}))};
}
