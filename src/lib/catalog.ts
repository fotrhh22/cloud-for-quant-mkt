import 'server-only';
import { neon } from '@neondatabase/serverless';
import type { DirectoryData, Faculty, FacultyAsset, University, FacultyKeyword, ResearchKeyword, FacultyProfile } from './data';

type UniversityRecord={id:string;scope_order:number;name:string;business_school:string;faculty_directory_url:string;logo:{local_url?:string;dark_background?:boolean}|null};
type FacultyRecord={id:string;name:string;university_id:string;rank:string;title_raw:string;official_profile_url:string|null;assets:Faculty['assets'];missing_fields:string[];issues:string[];checked_on:string;keywords?:FacultyKeyword[];research_works?:{id:string;title:string;year:number|null;abstract:string|null;venue:string;url:string;keywords?:ResearchKeyword[]}[];research_status?:string;research_count?:number;affiliation_source:Faculty['affiliationSource']};
const aliases:Record<number,string>={1:'Chicago Booth',2:'Penn Wharton',3:'Northwestern Kellogg',4:'Stanford GSB',5:'MIT Sloan',6:'Columbia Business School',7:'Yale SOM',8:'Duke Fuqua',9:'NYU Stern',10:'UC Berkeley Haas',11:'Harvard HBS',12:'UCLA Anderson',13:'Michigan Ross',14:'Carnegie Mellon Tepper',15:'Cornell Johnson',16:'Rochester Simon',17:'UT Austin McCombs',18:'UW Foster',19:'UNC Kenan-Flagler',20:'USC Marshall',21:'Minnesota Carlson',22:'WashU Olin',23:'UT Dallas Jindal',24:'Maryland Smith',25:'Purdue Daniels',26:'UC San Diego Rady',27:'Penn State Smeal',28:'Wisconsin–Madison',29:'Florida Warrington',30:'Ohio State Fisher',31:'Texas A&M Mays',32:'Illinois Gies',33:'Indiana Kelley',34:'Arizona Eller',35:'Boston University Questrom'};
export async function getDirectory():Promise<DirectoryData>{
 const url=process.env.DATABASE_URL;
 if(!url)throw new Error('Directory database is not configured');
 const sql=neon(url);
 const [schoolRows,facultyRows]=await sql.transaction([
  sql`SELECT payload FROM quant_mkt.directory_universities ORDER BY scope_order`,
  sql`SELECT (f.payload - 'research_works') || jsonb_build_object('research_count',jsonb_array_length(COALESCE(f.payload->'research_works','[]'::jsonb))) AS payload FROM quant_mkt.directory_faculty_records f JOIN quant_mkt.universities u ON u.id=f.university_id ORDER BY u.scope_order,f.payload->>'name'`,
 ]);
 const universities:University[]=schoolRows.map(row=>{const r=row.payload as UniversityRecord;return{id:r.id,name:r.name,school:r.business_school,shortName:aliases[r.scope_order]??r.name,color:'#e7edf5',source:r.faculty_directory_url,logoUrl:r.logo?.local_url??null,logoDark:r.logo?.dark_background??false};});
 const faculty:Faculty[]=facultyRows.map(row=>{const r=row.payload as FacultyRecord;return{id:r.id,name:r.name,universityId:r.university_id,rank:({full:'Professor',associate:'Associate Professor',assistant:'Assistant Professor'} as Record<string,string>)[r.rank]??r.rank,title:r.title_raw,phd:'',photoUrl:r.assets.photo?.url??null,websiteUrl:r.assets.personal_website?.url??null,cvUrl:r.assets.cv?.url??null,officialProfileUrl:r.official_profile_url,keywords:r.keywords??[],about:null,summary:null,papers:(r.research_works??[]).map(w=>({id:w.id,title:w.title,year:w.year,type:'Published' as const,abstract:w.abstract,venue:w.venue,url:w.url,keywords:w.keywords??[]})),researchStatus:r.research_status??'not_collected',researchCount:r.research_count??0,assets:r.assets,missingFields:r.missing_fields,issues:r.issues,checkedOn:r.checked_on,affiliationSource:r.affiliation_source};});
 if(!universities.length||!faculty.length)throw new Error('The directory has not been imported');
 return{universities,faculty};
}

export async function getFacultyResearch(id:string):Promise<Faculty['papers']|null>{
 const url=process.env.DATABASE_URL;if(!url)throw new Error('Directory database is not configured');
 const sql=neon(url);const rows=await sql`SELECT payload->'research_works' AS works FROM quant_mkt.directory_faculty_records WHERE faculty_id=${id}::uuid`;
 if(!rows.length)return null;
 const works=(rows[0].works??[]) as NonNullable<FacultyRecord['research_works']>;
 return works.map(w=>({id:w.id,title:w.title,year:w.year,type:'Published' as const,abstract:w.abstract,venue:w.venue,url:w.url,keywords:w.keywords??[]}));
}

export async function getFacultyProfile(id:string):Promise<FacultyProfile|null>{
 const url=process.env.DATABASE_URL;if(!url)throw new Error('Directory database is not configured');
 const sql=neon(url);const rows=await sql`SELECT f.payload->'research_works' AS works,b.text_en,b.text_ko,b.payload->'bio'->'sources' AS bio_sources,b.payload->'bio'->'grounding_metadata'->'searchEntryPoint'->>'renderedContent' AS attribution FROM quant_mkt.directory_faculty_records f LEFT JOIN quant_mkt.faculty_biographies b ON b.faculty_id=f.faculty_id WHERE f.faculty_id=${id}::uuid`;
 if(!rows.length)return null;const row=rows[0];const works=(row.works??[]) as NonNullable<FacultyRecord['research_works']>;
 return{papers:works.map(w=>({id:w.id,title:w.title,year:w.year,type:'Published' as const,abstract:w.abstract,venue:w.venue,url:w.url,keywords:w.keywords??[]})),bio:row.text_en?{textEn:row.text_en,textKo:row.text_ko,sources:row.bio_sources??[],searchAttributionHtml:row.attribution??null}:null};
}
