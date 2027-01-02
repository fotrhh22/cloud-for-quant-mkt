export type ResearchPeriod={year:number;month:number|null;count:number};
export type ResearchMetadata={journals:{id:string;name:string;count:number;latestPeriod:{year:number;month:number}|null}[];periods:ResearchPeriod[];total:number;linkedTotal:number;updatedAt:string|null};
export type LibraryArticle={yearSource?:'crossref'|'openalex';publication?:{doi:string;journal:string;year:number|string|null}|null;id:string;title:string;abstract:string|null;doi:string|null;url:string;journalId:string;journal:string;date:string;datePrecision:string;year:number;month:number|null;volume:string|null;issue:string|null;authors:{name:string;position:number}[];keywords:{id:string;name:string}[];facultyIds:string[]};
export type ResearchKeyword={id:string;name:string;count:number};
export type ResearchKeywordResults={items:ResearchKeyword[];total:number};
export type ResearchResults={items:LibraryArticle[];total:number;page:number;pageSize:number};
export type ResearchQuery={year:number|null;month:number|null;journal:string;query:string;keywords:string[];page:number};
