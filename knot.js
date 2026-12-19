// A trefoil tube, projected with hidden back faces and depth-sorted cross sections.
(() => {
  const canvas=document.getElementById('knot'), ctx=canvas.getContext('2d');
  const spin=document.getElementById('spin'), tau=Math.PI*2;
  const {sin,cos,hypot}=Math;
  const count=432, wires=56;
  const angles=Array.from({length:wires},(_,k)=>[cos(tau*k/wires),sin(tau*k/wires)]);
  const rings=Array.from({length:count},()=>Array.from({length:wires},()=>[0,0,0]));
  const normal=([x,y,z])=>{const n=hypot(x,y,z);return [x/n,y/n,z/n]};
  const cross=([x,y,z],[a,b,c])=>[y*c-z*b,z*a-x*c,x*b-y*a];
  const curve=Array.from({length:count},(_,i)=>{
    const t=tau*i/count;
    const c=[sin(t)+2*sin(2*t),cos(t)-2*cos(2*t),-sin(3*t)];
    const tangent=normal([cos(t)+4*cos(2*t),-sin(t)+4*sin(2*t),-3*cos(3*t)]);
    const u=normal(cross(tangent,[0,0,1])),v=cross(tangent,u);
    return {c,u,v};
  });
  let yaw=.14,pitch=-.06,roll=.32,playing=false,last=0;
  function draw(){
    const css=getComputedStyle(canvas), box=canvas.getBoundingClientRect();
    const w=box.width,h=box.height,ratio=Math.min(3,Math.max(2,devicePixelRatio));
    if(!w || !h)return;
    if(canvas.width!==Math.round(w*ratio)||canvas.height!==Math.round(h*ratio)){
      canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
    }
    ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,w,h);
    const ink=css.getPropertyValue('--ink'),paper=css.getPropertyValue('--paper'),hot=css.getPropertyValue('--hot');
    const rotate=([a,b,c])=>{
      const x=a*cos(yaw)-c*sin(yaw),z=c*cos(yaw)+a*sin(yaw);
      const y=b*cos(pitch)+z*sin(pitch);
      return [x*cos(roll)-y*sin(roll),x*sin(roll)+y*cos(roll),z*cos(pitch)-b*sin(pitch)];
    };
    const points=curve.map(({c,u,v})=>({c:rotate(c),u:rotate(u),v:rotate(v)}));
    const xs=points.map(p=>p.c[0]),ys=points.map(p=>p.c[1]);
    const l=Math.min(...xs),r=Math.max(...xs),t=Math.min(...ys),b=Math.max(...ys);
    const radius=.61,scale=Math.min(.95*w/(r-l+2*radius),.94*h/(b-t+2*radius));
    const tube=radius*scale;
    for (const [i,p] of points.entries()){
      const [x,y]=p.c;
      p.x=w/2+(x-(l+r)/2)*scale;p.y=h/2+(y-(t+b)/2)*scale;
      p.ring=rings[i];
      for(let k=0;k<wires;k++){
        const co=angles[k][0],si=angles[k][1],vertex=p.ring[k];
        vertex[0]=p.x+tube*(p.u[0]*co+p.v[0]*si);
        vertex[1]=p.y+tube*(p.u[1]*co+p.v[1]*si);
        vertex[2]=p.u[2]*co+p.v[2]*si;
      }
      const d=Math.max(1e-8,hypot(p.u[2],p.v[2]));
      p.dx=tube*(p.u[0]*p.v[2]-p.v[0]*p.u[2])/d;
      p.dy=tube*(p.u[1]*p.v[2]-p.v[1]*p.u[2])/d;
    }
    const order=points.map((p,i)=>i).sort((i,j)=>points[i].c[2]-points[j].c[2]);
    ctx.lineCap='round';ctx.lineJoin='round';
    const wt=Math.max(.62,scale/72);
    for(const i of order){
      const p=points[i],q=points[(i+1)%count];
      const red=i>=99 && i<243;
      const color=red?hot:ink;
      // Fill the visible tube before drawing its meridians.
      ctx.beginPath();
      ctx.moveTo(p.x-p.dx,p.y-p.dy);ctx.lineTo(q.x-q.dx,q.y-q.dy);
      ctx.lineTo(q.x+q.dx,q.y+q.dy);ctx.lineTo(p.x+p.dx,p.y+p.dy);
      ctx.closePath();ctx.fillStyle=paper;ctx.fill();ctx.strokeStyle=paper;ctx.lineWidth=.55;ctx.stroke();
      ctx.beginPath();
      for(let k=0;k<wires;k++){
        const a=p.ring[k],b=q.ring[k];
        if(a[2]+b[2]<0)continue;
        ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);
      }
      ctx.strokeStyle=color;ctx.lineWidth=wt*(red?1.25:.98);ctx.stroke();
      if(i%4===0){
        ctx.beginPath();
        for(let k=0;k<wires;k++){
          const a=p.ring[k],b=p.ring[(k+1)%wires];
          if(a[2]+b[2]<0)continue;
          ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);
        }
        ctx.globalAlpha=.53;ctx.lineWidth=wt*.9;ctx.stroke();ctx.globalAlpha=1;
      }
    }
  }
  const reduce=matchMedia('(prefers-reduced-motion: reduce)');
  let raf,drag,visible=true;
  function tick(now){
    if(!playing || !visible || document.hidden)return;
    if(now-last>=32){
      yaw=(yaw+Math.min(now-last,64)*.00023)%tau;
      draw();
      last=now;
    }
    raf=requestAnimationFrame(tick);
  }
  function schedule(){
    cancelAnimationFrame(raf);
    if(playing && visible && !document.hidden)raf=requestAnimationFrame(tick);
  }
  function play(v){
    playing=v;
    spin.setAttribute('data-playing',String(v));
    spin.title=v?'Pause rotation':'Play rotation';
    spin.setAttribute('aria-label',spin.title);
    schedule();
  }
  new IntersectionObserver(([entry])=>{
    visible=entry.isIntersecting;
    schedule();
  }).observe(canvas);
  document.addEventListener('visibilitychange',schedule);
  reduce.addEventListener('change',e=>{if(e.matches)play(false)});
  play(!reduce.matches);
  spin.onclick=()=>play(!playing);
  canvas.onpointerdown=e=>{
    play(false);drag=[e.clientX,e.clientY,yaw,pitch];canvas.setPointerCapture(e.pointerId);
  };
  canvas.onpointermove=e=>{
    if(!drag)return;
    yaw=drag[2]+.009*(e.clientX-drag[0]);pitch=drag[3]+.008*(e.clientY-drag[1]);draw();
  };
  canvas.onlostpointercapture=()=>{drag=null};
  canvas.onkeydown=e=>{
    if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home'].includes(e.key))return;
    e.preventDefault();play(false);
    if(e.key==='Home'){yaw=.14;pitch=-.06}
    if(e.key==='ArrowLeft')yaw-=.1;if(e.key==='ArrowRight')yaw+=.1;
    if(e.key==='ArrowDown')pitch+=.1;if(e.key==='ArrowUp')pitch-=.1;
    draw();
  };
  window.addEventListener('palette',draw);
  new ResizeObserver(draw).observe(canvas);
})();
