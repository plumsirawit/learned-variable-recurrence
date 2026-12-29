'use strict';
const el = id => document.getElementById(id);
const navlinks=[...el('menu').querySelectorAll('a[href^="#"]')];
function markSection(){
  const current=navlinks.filter(a=>document.querySelector(a.hash).getBoundingClientRect().top<=120).pop();
  for(const a of navlinks){
    const selected=a===current;
    a.classList.toggle('current',selected);
    if(selected)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');
  }
}
window.addEventListener('scroll',markSection,{passive:true});markSection();

// Preserve links to individual chapters when arriving from another page.
function revealChapter(){
  const id=window.location.hash.slice(1);
  if(!id.startsWith('log-'))return;
  const chapter=el(id);
  if(chapter?.matches('details.chapter')){
    chapter.open=true;
    chapter.scrollIntoView({behavior:'instant'});
  }
}
window.addEventListener('hashchange',revealChapter);
revealChapter();
// Closing a long chapter above the new one can move its heading offscreen.
el('log').addEventListener('toggle',({target})=>{
  if(target.open && target.getBoundingClientRect().top<78){
    target.scrollIntoView({behavior:'instant'});
  }
},true);

function add(parent,tag,words,cls){
  const node=document.createElement(tag);node.textContent=words;
  if(cls)node.className=cls;parent.append(node);return node;
}
function options(parent,items,choose){
  const buttons=items.map(({name,label},i)=>{
    const b=add(parent,'button',name||label);
    b.onclick=()=>select(i);return b;
  });
  function select(i){
    buttons.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
    choose(items[i]);
  }
  select(0);
}
function study(data){
  const left=el('finding'),right=el('plot');
  left.replaceChildren();right.replaceChildren();
  add(left,'div',data.tag,'eyeline');add(left,'h3',data.title);
  add(left,'p',data.body);add(left,'p',data.caution,'small');
  add(left,'a','Read experiment report','ext').href=data.url;
  const picker=add(right,'div','','picker');
  add(picker,'strong',data.control);
  const choices=add(picker,'div','');
  choices.setAttribute('role','group');choices.setAttribute('aria-label',data.control);
  add(right,'div',data.metric,'plot-title');
  const chart=add(right,'div','');
  chart.setAttribute('aria-live','polite');chart.setAttribute('aria-atomic','true');
  const groups=data.series.map(title=>{
    const group=add(chart,'div','','series');add(group,'strong',title);
    return data.names.map((name,j)=>{
      const hot=data.accent?data.accent.includes(name):j%2===0;
      const row=add(group,'div','',hot?'chartrow hot':'chartrow');
      add(row,'span',name);
      const bar=add(add(row,'div','','track'),'div','','barline');
      const out=add(row,'output','');return {bar,out};
    });
  });
  options(choices,data.variants,variant=>{
    groups.forEach((group,i)=>group.forEach(({bar,out},j)=>{
      const value=variant.values[i][j];
      bar.style.width=(100*value/data.max)+'%';
      out.value=(data.decimals==null?String(value):value.toFixed(data.decimals))+(data.unit||'');
    }));
  });
  add(right,'p',data.notes,'small');
}
fetch('results.json').then(r=>r.json()).then(data=>options(el('studies'),data,study)).catch(()=>{
  el('plot').textContent='The interactive data could not load. Use the experiment report or download the JSON above.';
});
