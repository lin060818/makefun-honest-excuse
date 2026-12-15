import{readdirSync as r,readFileSync as f,writeFileSync as w,mkdirSync as m}from'fs'
m('/output',{recursive:true})
for(let n of r('/input').filter(x=>x.endsWith('.in'))){
let[,...a]=f('/input/'+n,'utf8').trim().split(/\s+/)
w('/output/'+n.slice(0,-3)+'.out',a.map(s=>s.replace(/(.)\1*/g,x=>x.length+x[0])).join('\n')+'\n')}
