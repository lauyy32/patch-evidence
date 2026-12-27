import fs from 'node:fs';
const [name,order]=process.argv.slice(2);
const spec='http://json-schema.org/draft-07/schema#';
const m=await import(name+(name.startsWith('@hyperjump')?'/draft-07':''));
const mod=m.default??m;
const tests=JSON.parse(fs.readFileSync('inputs.json','utf8'));
const run=async (i,s,x)=>{
 if(name==='ajv')return new mod({strict:false,logger:false}).compile(s)(x);
 if(name==='jsonschema')return new mod.Validator().validate(x,s).valid;
 if(name==='@cfworker/json-schema')return new (m.Validator??mod.Validator)(s,'7').validate(x).valid;
 if(name==='@exodus/schemasafe')return (m.validator??mod.validator)(s,{mode:'lax'})(x);
 if(name==='json-schema-library')return (m.compileSchema??mod.compileSchema)({$schema:spec,...s}).validate(x).valid;
 if(name==='@hyperjump/json-schema'){
  const uri='https://example.org/q/'+i;
  await (m.registerSchema??m.addSchema)({$schema:spec,...s},uri);
  return (await m.validate(uri,x)).valid;
 }
 if(name==='z-schema'){
  const z=mod.create();
  try{let v=z.validate(x,{$schema:spec,...s});return v===undefined?true:v}
  catch(e){if(Array.isArray(e.details))return false;throw e}
 }
};
const out=Array(tests.length).fill('?');let errors=0;
for(const i of (order==='reverse'?tests.keys().toArray().reverse():tests.keys())){
 try{
  const v=await run(i,...tests[i]);
  if(typeof v!='boolean') throw Error('non-boolean '+String(v).slice(0,50));
  out[i]=Number(v);
 }catch(e){if(++errors<=2)console.error(i,String(e).slice(0,140))}
}
console.log('OUTPUT '+out.join(''));
