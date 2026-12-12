// Read-only pixel measurements for SVG/CSS layout; original raster files are unchanged.
import fs from 'node:fs';
import path from 'node:path';
import sharp from 'sharp';
const base=process.cwd();
const logos=JSON.parse(fs.readFileSync('data/university_logos.json','utf8'));
const FRAME_W=144,FRAME_H=76,TARGET_INK=1550;
const result={};
for(const logo of logos){
 const file=path.join(base,'public',logo.local_url);
 const {data,info}=await sharp(file).ensureAlpha().raw().toBuffer({resolveWithObject:true});
 const {width:w,height:h,channels:c}=info;
 const columns=new Uint32Array(w),rows=new Uint32Array(h);
 let ink=0;
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  const i=(y*w+x)*c;
  if(data[i+3]>=40&&Math.min(data[i],data[i+1],data[i+2])<235){columns[x]++;rows[y]++;ink++;}
 }
 // Reject isolated compression speckles before locating visible bounds.
 const xt=Math.max(2,Math.floor(h*0.003)),yt=Math.max(2,Math.floor(w*0.003));
 let left=0,right=w-1,top=0,bottom=h-1;
 while(left<right&&columns[left]<xt)left++;
 while(right>left&&columns[right]<xt)right--;
 while(top<bottom&&rows[top]<yt)top++;
 while(bottom>top&&rows[bottom]<yt)bottom--;
 const pad=Math.max(2,Math.round(Math.min(right-left+1,bottom-top+1)*0.025));
 left=Math.max(0,left-pad);right=Math.min(w-1,right+pad);top=Math.max(0,top-pad);bottom=Math.min(h-1,bottom+pad);
 const cw=right-left+1,ch=bottom-top+1;
 let croppedInk=0;
 for(let y=top;y<=bottom;y++)for(let x=left;x<=right;x++){
  const i=(y*w+x)*c;
  if(data[i+3]>=40&&Math.min(data[i],data[i+1],data[i+2])<235)croppedInk++;
 }
 const wide=cw/ch>5.5;
 const fit=Math.min(FRAME_W*(wide?1.22:1)/cw,FRAME_H/ch);
 const optical=Math.sqrt(TARGET_INK/Math.max(croppedInk,1));
 // Square seals shrink; long wordmarks get the available width, without distortion.
 const scale=wide?fit:Math.min(fit,Math.max(fit*0.62,optical));
 result[`u${logo.school}`]={viewBox:`${left} ${top} ${cw} ${ch}`,imageWidth:w,imageHeight:h,widthPercent:+(cw*scale/FRAME_W*100).toFixed(2),heightPercent:+(ch*scale/FRAME_H*100).toFixed(2),sha256:logo.sha256,sourceFile:logo.source_file};
}
fs.writeFileSync('data/logo_layouts.json',JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify({logos:Object.keys(result).length,method:'visible bounds plus optical ink area; SVG/CSS only',originalFilesChanged:false}));
