export const labCategories = [
 {id:'quant_marketing_labs',label:'Quant Marketing Labs'},
 {id:'marketing_centers_groups',label:'Marketing Centers & Groups'},
 {id:'interdisciplinary',label:'Interdisciplinary Research'},
] as const;
export type LabCategory=typeof labCategories[number]['id'];
export type Lab={id:string;name:string;universityId:string;category:LabCategory;websiteUrl:string;description:string;externalAffiliation:boolean;faculty:{id:string;roles:string[]}[]};
export type LabsData={items:Lab[]};
