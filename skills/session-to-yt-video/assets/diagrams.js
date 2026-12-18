// Paper-world diagrams for lines with v "D:<name>" (spliced into the template by build.py).
// A diagram is fn(lt, k0, t): lt = seconds since its D run started, k0 = index of the run's first line in L
// (L[k0+1].start = when the next narration line starts, so a second idea can appear exactly on that line),
// t = global time. Draw on the 2D context g: a 1920×1080 canvas shown at scale 0.8 on paper.
// Rules: deterministic in t (use rng(seed), never Math.random/Date), ink on paper, one idea per diagram,
// animate the idea itself (values changing, items moving), no boxes-and-badges slides.
const cv=document.getElementById('dia'),g=cv.getContext('2d');
const INK='#1B1916',GREY='#8A8379',ACCENT='#D4603A',PAPER='#EFEBE3';
const rgb=(c,a=1)=>`rgba(${c[0]},${c[1]},${c[2]},${a})`;
function text(s,x,y,font,col=INK,align='left',alpha=1){g.globalAlpha=alpha;g.font=font;g.fillStyle=col;g.textAlign=align;g.fillText(s,x,y);g.globalAlpha=1}
function heading(s,x,y,a){text(s,x,y,"400 54px 'Archivo Black'",INK,'left',a)}
function label(s,x,y,a,col=GREY){text(s,x,y,"700 26px Lato",col,'left',a)}
// ping-pong 0→1→0 with holds at both ends: for looping before/after demos
function cyc(lt,period,hold){const m=lt%period;const half=period/2;const tr=half-hold;if(m<hold)return 0;if(m<half)return eio((m-hold)/tr);if(m<half+hold)return 1;return 1-eio((m-half-hold)/tr)}

// EXAMPLE: a value lerping from A to B inside a fixed time budget, drawn as a progress bar with the time on it.
// Use with v "D:lerp". Replace or add your own, then register them in DIA.
function dLerp(lt,k0,t){const x0=210,W=1500,y=480,ms=750;
  heading('A fixed time budget, and a smooth blend.',x0,200,eout(lt/.6));
  const f=cyc(lt,4,.8);
  g.fillStyle='#D9D2C6';g.fillRect(x0,y,W,10);g.fillStyle=INK;g.fillRect(x0,y,W*f,10);
  text(`${Math.round(f*ms)} ms`,x0+W*f,y-24,"700 34px 'IBM Plex Mono'",INK,'center');
  label('old value',x0,y+60,1);text(`new value · ${ms} ms`,x0+W,y+60,"700 26px Lato",GREY,'right');
  const k1=L[k0+1];if(k1&&t>k1.start)label('every frame in between is a real value',x0,y+140,eout((t-k1.start)/.5),ACCENT)}

// name used after "D:" in direction.py / script.json  ->  function
const DIA={lerp:dLerp};
let lastDia=null;
function renderDia(t,k){if(k<0||!DIA[L[k].v.slice(2)]){if(lastDia!==null){g.clearRect(0,0,1920,1080);lastDia=null}return}
  const k0=runStart(k);const lt=t-L[k0].v0;g.clearRect(0,0,1920,1080);lastDia=k0;DIA[L[k].v.slice(2)](lt,k0,t)}
