// Theme and mobile navigation shared by both pages.
(() => {
  'use strict';
  const el = id => document.getElementById(id);
  const theme = el('theme');
  function syncTheme(){
    const dark = getComputedStyle(document.documentElement).colorScheme === 'dark';
    theme.setAttribute('aria-pressed', String(dark));
    theme.setAttribute('aria-label','Dark mode');
    window.dispatchEvent(new Event('palette'));
  }
  theme.onclick=()=>{
    const t=theme.getAttribute('aria-pressed')==='true'?'light':'dark';
    document.documentElement.dataset.theme=t;
    try {localStorage.setItem('lvr-theme',t)} catch {}
    syncTheme();
  };
  syncTheme();
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change',syncTheme);
  const menu=el('menu'),button=el('hamb');
  function expand(open){
    button.setAttribute('aria-expanded',String(open));
    menu.classList.toggle('open',open);
  }
  button.onclick=()=>expand(!menu.classList.contains('open'));
  document.addEventListener('click',e=>{if(!button.contains(e.target))expand(false)});
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape' && menu.classList.contains('open')){expand(false);button.focus()}
  });
})();
