// Execute the actual embedded search index with the production catalogue.
const fs = require('node:fs')
const vm = require('node:vm')
const assert = require('node:assert/strict')
const read = path => fs.readFileSync(path,'utf8')
const londonData = JSON.parse(read('data/london.json'))
const app = read('index.html').match(/<script id="app-source"[^>]*>([\s\S]*?)<\/script>/)[1]
const nodes = {}
const context = vm.createContext({
  londonData, document: { getElementById: id => nodes[id] ??= {} }
})
vm.runInContext(app,context)
for (const row of londonData) {
  const matches = context.findLocal(row.name)
  assert(matches.some(h => h.r.id === row.id && h.score === 100), row.id)
}
for (const [q,id] of [['Goldfinger Evi','2-willow-road'],['Emery Walker Evi','7-hammersmith-terrace'],['Britanya Müzesi','british-museum'],['V&A','victoria-and-albert-museum']]) {
  assert.equal(context.findLocal(q)[0]?.r.id,id,q)
}
nodes.q = {value:'zzzxxyy'}
nodes.search.onsubmit({preventDefault(){}})
assert.match(nodes.out.textContent,/Londra kataloğunda/)
console.log(londonData.length,'museum searches passed')
