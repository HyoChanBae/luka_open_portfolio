const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync('luka/src/main/webapp/resources/js/page/all-accounts.js','utf8');
const ctx={};vm.createContext(ctx);
vm.runInContext(source.slice(source.indexOf('  function purchasePriceText('),source.indexOf('  function input(r,f,i,extra)')),ctx);
function field(value,start=value.length,end=start){return {value,selectionStart:start,selectionEnd:end,setSelectionRange(a,b){this.selectionStart=a;this.selectionEnd=b;}};}
test('purchase prices group integer digits without rounding fractional digits',()=>{
  for(const [value,want] of [['333500','333,500'],['100','100'],['1000','1,000'],['1234567.8900','1,234,567.8900'],['28.88','28.88'],['1000.','1,000.'],['',''],['1,234,567','1,234,567']])assert.equal(ctx.purchasePriceText(value),want);
});
test('typing the fourth digit immediately adds a comma while retaining raw numeric value',()=>{
  const el=field('1000');assert.equal(ctx.formatPurchasePriceInput(el),'1000');assert.equal(el.value,'1,000');assert.equal(el.selectionStart,5);
});
test('editing within an amount keeps the caret next to the edited digit',()=>{
  const el=field('12,934',4);assert.equal(ctx.formatPurchasePriceInput(el),'12934');assert.equal(el.value,'12,934');assert.equal(el.selectionStart,4);
  const middle=field('12345',3);ctx.formatPurchasePriceInput(middle);assert.equal(middle.value,'12,345');assert.equal(middle.selectionStart,4);
});
test('deleting digits regroups and preserves decimal typing and selections',()=>{
  const el=field('1,00',1);ctx.formatPurchasePriceInput(el);assert.equal(el.value,'100');assert.equal(el.selectionStart,1);
  const selected=field('1234567.50',1,5);ctx.formatPurchasePriceInput(selected);assert.equal(selected.value,'1,234,567.50');assert.equal(selected.selectionStart,1);assert.equal(selected.selectionEnd,7);
  const decimal=field('1000.');assert.equal(ctx.formatPurchasePriceInput(decimal),'1000.');assert.equal(decimal.value,'1,000.');assert.equal(decimal.selectionStart,6);
});
