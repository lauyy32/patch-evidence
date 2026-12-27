import fs from 'node:fs';
process.env.TZ='UTC';
const {names,inputs}=JSON.parse(fs.readFileSync('data','utf8'));
const actions={
 commonmark:m=>{const p=new m.Parser(),r=new m.HtmlRenderer();return x=>r.render(p.parse(x))},
 'markdown-it':m=>{const p=new m.default('commonmark');return x=>p.render(x)},
 micromark:m=>x=>m.micromark(x,{allowDangerousHtml:true,allowDangerousProtocol:true}),
 marked:m=>x=>m.marked.parse(x,{gfm:false}),
 'unicode-segmenter':m=>x=>Array.from(m.splitGraphemes(x)),
 graphemer:m=>{let p=new (m.default.default??m.default)();return x=>p.splitGraphemes(x)},
 'grapheme-splitter':m=>{let p=new m.default();return x=>p.splitGraphemes(x)},
 graphemesplit:m=>x=>m.default(x),
 Intl:()=>{let p=new Intl.Segmenter('en',{granularity:'grapheme'});return x=>Array.from(p.segment(x),q=>q.segment)},
 '@iarna/toml':m=>x=>m.default.parse(x),
 '@ltd/j-toml':m=>x=>(m.parse??m.default.parse)(x,{joiner:'\n'}),
 'smol-toml':m=>x=>m.parse(x),
 toml:m=>x=>m.default.parse(x),
 'js-toml':m=>x=>m.load(x),
 uritemplate:m=>([x,v])=>m.default.parse(x).expand(v),
 'url-template':m=>([x,v])=>m.parseTemplate(x).expand(v),
 'uri-templates':m=>([x,v])=>m.default(x).fill(v),
 'uri-template':m=>([x,v])=>m.default.parse(x).expand(v),
 'uri-template-lite':m=>([x,v])=>(m.default??m).expand(x,v),
 luxon:m=>x=>{let d=m.DateTime.fromISO(x,{zone:'utc'});return [d.weekYear,d.weekNumber]},
 'date-fns':m=>x=>[m.getISOWeekYear(new Date(x)),m.getISOWeek(new Date(x))],
 moment:m=>x=>{let d=m.default.utc(new Date(x));return [d.isoWeekYear(),d.isoWeek()]},
 dayjs:async m=>{m.default.extend((await import('dayjs/plugin/isoWeek.js')).default);return x=>{let d=m.default(new Date(x));return [d.isoWeekYear(),d.isoWeek()]}},
 '@js-joda/core':m=>x=>{let d=m.LocalDate.parse(x);return [d.get(m.IsoFields.WEEK_BASED_YEAR),d.get(m.IsoFields.WEEK_OF_WEEK_BASED_YEAR)]},
 semver:m=>x=>Math.sign(m.default.compare(...x)),
 'compare-versions':m=>x=>Math.sign(m.compareVersions(...x)),
 'semver-parser':m=>x=>Math.sign(m.compareSemVer(...x)),
 'semver-compare-lite':m=>x=>Math.sign(m.default(...x))
};
let output={};
for(const [field,engines] of Object.entries(names)){
 for(const n of engines){
  let f;
  try{f=await actions[n](n==='Intl'?{}:await import(n==='unicode-segmenter'?n+'/grapheme':n))}
  catch(e){console.error(n,String(e).slice(0,130));continue}
  const values=[];
  let err=0;
  for(const q of inputs[field]){
   try{
    const v=await f(structuredClone(q));
    values.push(field==='toml'?true:v);
   }catch(e){
    if(err++<2)console.error(n,String(e).slice(0,130));
    values.push(field==='toml' && !(e instanceof TypeError && /not a function/.test(e.message))?false:null)
   }
  }
  output[n]=values
 }
}
console.log('RESULT '+JSON.stringify(output));
