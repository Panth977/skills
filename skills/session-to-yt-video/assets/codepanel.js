// Code panel on the paper world, used by lines with v "D:code".
// Configure in project.json: "code": {"file": "starter-code.js.txt", "title": "src/…/file.js", "note": "— the starter",
//   "blocks": [[27,30],[39,40]], "hl": {"0": [28], "1": [40]}}   (spliced into the template by build.py)
const CODEEL=document.getElementById('code');
const CCF=D.cfg.code||{};
// line ranges of the code file to show, with a ⋯ gap between them
const BLOCKS=CCF.blocks||[];
// {line offset in the D:code run: [code line numbers to mark while that narration line plays]}
const HL=CCF.hl||{};
CODEEL.innerHTML='<div class="fn">'+esc(CCF.title||'')+' <span>'+esc(CCF.note||'')+'</span></div><pre>'+BLOCKS.map(([a,b])=>{let s='';for(let n=a;n<=b;n++)s+=`<span class="ln" data-n="${n}"><span class="mk"></span><i>${n}</i>${esc(D.code[n-1]||'')}</span>`;return s}).join('<span class="gap">⋯</span>')+'</pre>';
const LNS=[...CODEEL.querySelectorAll('.ln')];
function renderCode(t,k){if(k<0){CODEEL.style.opacity=0;return}const k0=runStart(k);CODEEL.style.opacity=1;
  LNS.forEach(el=>{const n=+el.dataset.n;let w=0;for(const [ix,arr] of Object.entries(HL)){const ln=L[k0+ +ix];if(!ln)continue;const j=arr.indexOf(n);if(j<0)continue;w=Math.max(w,eout((t-ln.start-j*.35)/.5))}
    el.querySelector('.mk').style.width=(w*Math.min(960,(el.textContent.length-String(n).length)*13.2+20)).toFixed(1)+'px'})}

