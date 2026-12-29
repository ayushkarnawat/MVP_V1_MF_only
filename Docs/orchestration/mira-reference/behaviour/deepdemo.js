// ---------- 1,000 lives: real sums in this page, no AI ----------
(function(){
var $=function(i){return document.getElementById(i)},U=window.MUI,still=matchMedia("(prefers-reduced-motion:reduce)").matches;
function inr(n){var a=Math.abs(Math.round(n)),t=String(a),l=t.slice(-3),h=t.slice(0,-3);if(h)l=h.replace(/\B(?=(\d\d)+$)/g,",")+","+l;return (n<0?"−":"")+"₹"+l}
function lk(n){n=Math.max(0,n);return n>=1e7?"₹"+(n/1e7).toFixed(2)+" crore":n<1e5?inr(Math.round(n/1e3)*1e3):"₹"+(n/1e5).toFixed(1)+" lakh"}
function lw(n){return lk(n).replace(".0 lakh"," lakh").replace(".00 crore"," crore")}
function esc(t){return String(t).replace(/[&<>"']/g,function(c){return "&#"+c.charCodeAt(0)+";"})}
function yrs(y){return y+(y===1?" year":" years")}
var N=1000,MX=120,LM=360,seed=20261228,Z=new Float32Array(N*MX),Y2=null,cv=$("lvc"),cx=cv.getContext("2d"),CW=670,CH=360,dp=2,L=[],pos=[],sel=-1,an=null,ln={};cv.width=CW*dp;cv.height=CH*dp;
function rnd(){seed=(seed*1664525+1013904223)>>>0;return (seed+.5)/4294967296}
function nrm(){return Math.sqrt(-2*Math.log(rnd()))*Math.cos(6.283185307*rnd())}
for(var i=0;i<Z.length;i++)Z[i]=nrm();
// shares: 10% a year, 17% swings. Retirement: half in steady funds, so 9% and 10%. Prices rise 6% a year.
var VM=.17/Math.sqrt(12),MU=Math.log(1.10)/12-VM*VM/2,V2=.10/Math.sqrt(12),M2=Math.log(1.09)/12-V2*V2/2,INF=1.06,G=new Float32Array(N*MX);
for(i=0;i<Z.length;i++)G[i]=Math.exp(MU+VM*Z[i]);
function z2(k,m){if(m<MX)return Z[k*MX+m];if(!Y2){Y2=new Float32Array(N*(LM-MX));for(var j=0;j<Y2.length;j++)Y2[j]=nrm()}return Y2[k*(LM-MX)+m-MX]}
// the scenarios
var S={
college:{c:"College",n:"Aarav’s college",q:"Will Aarav’s college money be enough?",now:12e5,s:15000,y:5.5,g:35,gr:[15,60,1],l:["SIP each month","Fees are due","The fees"],line:"The college fees",ok:"Lives that reach the fees",end:"Aarav’s fund ends at",done:"The fees are paid, with ",kl:"college",fix:1},
house:{c:"House",n:"the house",q:"Can we buy the house in four years?",now:8e5,s:10000,y:4,g:20,gr:[8,50,1],l:["SIP each month","Buy it","The down payment"],line:"The down payment",ok:"Lives that can buy it",end:"The house money ends at",done:"The down payment is ready, with ",kl:"the house"},
car:{c:"Car",n:"the car",q:"Can we buy the car without a loan?",now:2e5,s:8000,y:3,g:6,gr:[3,20,.5],l:["SIP each month","Buy it","The price"],line:"The car",ok:"Lives that can buy it",end:"The car money ends at",done:"Paid in full, with ",kl:"the car"},
retire:{last:1,c:"Retirement",n:"your retirement",q:"If I stop work, will the money last?",s:60000,y:25,g:150,gr:[50,400,5],l:["You spend each month, today’s prices","It must last","Money when you stop"],line:"Lasts "}
},cur="college",AG={s:33000,pot:22e5,on:{},add:{}},draft=null;
function T(k,y){return S[k].g*1e5*Math.pow(INF,(y||due(k))-S[k].y)} // a later goal costs more
function due(k){return Math.min(10,S[k].y+(AG.add[k]||0))}
function saves(){return ["college","house","car","own"].filter(function(k){return S[k]})}
function inn(){return saves().filter(function(k){return AG.on[k]!==false}).sort(function(a,b){return due(a)-due(b)})}
function life(k,g){var v=g.now,n=g.y*12,pk=v,dd=0,at=0,p=[v],ix=1,ip=1;for(var m=0;m<n;m++){var r=G[k*MX+m];v=(v+g.s)*r;ix*=r;if(ix>ip)ip=ix;if(ix/ip-1<dd){dd=ix/ip-1;at=m+1}p.push(v)}return {v:v,s:v,ok:v>=g.g*1e5,dd:dd,at:at,p:p}}
function lasts(k,g){var v=g.g*1e5,n=g.y*12,w=g.s,up=Math.pow(INF,1/12),dd=0,at=0,ix=1,ip=1,p=[v],o=0;for(var m=0;m<n;m++){var r=Math.exp(M2+V2*z2(k,m));if(!o){v=(v-w)*r;w*=up;if(v<=0){v=0;o=m+1}}ix*=r;if(ix>ip)ip=ix;if(ix/ip-1<dd){dd=ix/ip-1;at=m+1}p.push(v);if(o)break}return {v:v,s:o?o-n:v,ok:!o,out:o,dd:dd,at:at,p:p,n:n}}
// one pot, goals paid in the order they fall due. A goal the pot cannot meet takes what is there.
function pots(k,gs,s,path){var v=AG.pot,m=0,sh=0,hit=[],p=path?[v]:null,dd=0,at=0,ix=1,ip=1;gs.forEach(function(q){for(var e=Math.round(q[1]*12);m<e;m++){var r=G[k*MX+m];v=(v+s)*r;if(path){ix*=r;if(ix>ip)ip=ix;if(ix/ip-1<dd){dd=ix/ip-1;at=m+1}p.push(v)}}var ok=v>=q[2];hit.push(ok);if(ok)v-=q[2];else{sh+=q[2]-v;v=0}if(path)p[p.length-1]=v});return {v:v,sh:sh,s:sh?-sh:v,ok:!sh,hit:hit,p:p,dd:dd,at:at}}
function gl(ks,mv){return ks.map(function(k){var y=Math.min(10,due(k)+(mv===k?1:0));return [k,y,T(k,y)]}).sort(function(a,b){return a[1]-b[1]})}
function count(gs,s){var c=0;for(var k=0;k<N;k++)if(pots(k,gs,s).ok)c++;return c}
function lab(){var g=S[cur],a=cur==="all";$("lvr").classList.toggle("off",a);$("lva").classList.toggle("off",!a);$("lvn").classList.add("off");$("lvs").classList.remove("off");
 [].forEach.call($("lvk").children,function(b){b.setAttribute("aria-pressed",String(b.dataset.k===cur))});
 $("lvh").textContent=a?"1,000 lives, all your goals at once":g.last?"1,000 lives, after you stop work":"1,000 lives, from today to "+g.n;$("lvp").textContent=a?"all your goals":g.n;
 if(a){$("lvq").textContent="Can we have all of it?";$("lvd").textContent="Alone, each goal may look fine. But it is the same money: "+lw(AG.pot)+" today.";$("las").value=AG.s;return}
 $("lvq").textContent=g.q;$("lvd").textContent=g.last?"Say you stop with half in shares and half in steady funds. Your spending rises 6% a year.":(g.now?"You have "+lw(g.now)+" for it today. ":"You have nothing set aside for it yet. ")+"Move these and watch the dots.";
 $("ll1").textContent=g.l[0];$("ll2").textContent=g.l[1];$("ll3").textContent=g.l[2];
 function set(e,a,b,c,v){e.min=a;e.max=b;e.step=c;e.value=v}
 if(g.last){set($("ls"),20000,200000,5000,g.s);set($("ly"),10,30,1,g.y)}else{set($("ls"),0,50000,1000,g.s);set($("ly"),g.y<3?1:3,10,.5,g.y);if(cur!=="college")set($("ly"),1,10,.5,g.y)}
 set($("lg"),g.gr[0],g.gr[1],g.gr[2],g.g)}
function place(z,q,al){var B=44,cnt=Array.apply(0,Array(B)).map(function(){return 0}),w=(CW-20)/B;L.forEach(function(x){var b=Math.max(0,Math.min(B-1,Math.floor(q(x)*B)));if(al){var e=Math.round(z*B);b=x.ok?Math.max(b,e):Math.min(b,e-1)}x.b=b;x.h=++cnt[b]});
 var mx=Math.max.apply(0,cnt),col=Math.max(1,Math.ceil(mx*7/(CH-64))),rh=(CH-64)/Math.ceil(mx/col);L.forEach(function(x){var j=(x.h-1)%col,row=Math.floor((x.h-1)/col);x.X=10+x.b*w+w/2+(j-(col-1)/2)*(w/col);x.Y=CH-34-row*rh});calc.r=Math.max(.7,Math.min(w/col/2-.5,rh/2-.3,5.5));calc.g=10+(al?Math.round(z*B)/B:z)*(CW-20)}
function stat(a,b,c,d,e,f){$("lk1").textContent=a;$("lok").textContent=b;$("lk2").textContent=c;$("lmid").textContent=d;$("lk3").textContent=e;$("lbad").textContent=f}
function calc(first){var g=S[cur],k,x,so,a=cur==="all";L=[];
 if(a){var ks=inn(),gs=gl(ks);AG.s=+$("las").value;$("lasv").textContent=inr(AG.s);for(k=0;k<N;k++){x=pots(k,gs,AG.s,true);x.k=k;L.push(x)}}
 else{g.s=+$("ls").value;g.y=+$("ly").value;g.g=+$("lg").value;$("lsv").textContent=inr(g.s);$("lyv").textContent=(g.last?"":"in ")+yrs(g.y);$("lgv2").textContent=lw(g.g*1e5);for(k=0;k<N;k++){x=g.last?lasts(k,g):life(k,g);x.k=k;L.push(x)}
  $("lnow").textContent=g.last?"":"About "+lw(g.g*1e5/Math.pow(INF,g.y))+" at today’s prices, if they rise 6% a year."}
 so=L.slice().sort(function(p,q){return p.s-q.s});var ok=L.filter(function(x){return x.ok}).length;
 function say(x){return a?(x.sh?"Short "+lk(x.sh):lk(x.v)+" left"):g.last?(x.out?"Out in year "+Math.ceil(x.out/12):lk(x.v)+" left"):lk(x.v)}
 stat(a?"Lives that pay for all":g.last?"Lives where it lasts":g.ok,ok+" of 1,000",a||g.last?"The middle life":"The middle life ends with",say(so[500]),a||g.last?"1 in 10 do worse than":"1 in 10 end below",say(so[100]));
 if(a){var A=Math.max(so[20].sh,1e5),C=Math.max(so[980].v,1e5),z=Math.min(.8,Math.max(.12,A/(A+C)));place(z,function(x){return x.sh?z*(1-x.sh/A):z+(1-z)*x.v/C},1);ln={t:"All paid for",l:"Short by "+lw(Math.round(A/1e5)*1e5),r:lw(Math.round(C/1e5)*1e5)+" left"};rows(ok)}
 else if(g.last){var C2=Math.max(so[950].v,1e5);place(.42,function(x){return x.out?.42*x.out/x.n:.42+.58*x.v/C2},1);ln={t:"Lasts "+yrs(g.y),l:"Runs out early",r:"Lots left over"}}
 else{var gg=g.g*1e5;place(1/2.4,function(x){return x.v/(gg*2.4)},0);ln={t:g.line+", "+lw(gg),l:"₹0",r:lw(Math.round(g.g*2.4)*1e5)+" or more"}}
 cv.setAttribute("aria-label","1,000 dots, one for each possible future. "+ok+" are green, which means the plan works. Totals are written below.");
 move(first);if(sel>=0)tell(sel);window.fillR()}
function rows(ok){var ks=inn(),h="",best=[ok,null,""];saves().sort(function(a,b){return due(a)-due(b)}).forEach(function(k){var on=ks.indexOf(k)>=0,i=ks.indexOf(k),al=count([[k,due(k),T(k)]],AG.s),tg=on?L.filter(function(x){return x.hit[i]}).length:0;
  h+='<div class="gr'+(on?"":" no2")+'"><label><input type="checkbox" data-on="'+k+'"'+(on?" checked":"")+'> <span>'+esc(S[k].c)+', '+lw(T(k))+'</span></label><span class="stp">'+(S[k].fix?'<b>'+yrs(due(k))+'</b>':'<button type="button" data-mv="-1" data-g="'+k+'" aria-label="'+esc(S[k].c)+': one year sooner"'+(due(k)<=1?" disabled":"")+'>−</button><b>'+yrs(due(k))+'</b><button type="button" data-mv="1" data-g="'+k+'" aria-label="'+esc(S[k].c)+': one year later"'+(due(k)>=10?" disabled":"")+'>+</button>')+'</span><small>'+(on?"Alone "+al+". With the rest "+tg+"."+(S[k].fix?" The date cannot move.":""):"Left out")+'</small></div>'});$("lar").innerHTML=h;
 if(ks.length){ks.forEach(function(k){if(due(k)>=10||S[k].fix)return;var c=count(gl(ks,k),AG.s);if(c>best[0])best=[c,k,S[k].kl+", one year later"]});var c5=AG.s+5000<=1e5?count(gl(ks),AG.s+5000):0;if(c5>best[0])best=[c5,"+","₹5,000 more each month"]}
 calc.best=best[1];$("lab").innerHTML=!ks.length?"Tick at least one goal.":ok>=950?"<b>All of it fits</b> in "+ok+" of 1,000 lives.":best[1]?"<b>What helps most:</b> "+esc(best[2])+". That makes it "+best[0]+" of 1,000.":"No single small change helps here.";$("lat").classList.toggle("off",!ks.length||ok>=950||!best[1])}
function css(n){return getComputedStyle(cv).getPropertyValue(n).trim()}
function paint(f){cx.setTransform(dp,0,0,dp,0,0);cx.clearRect(0,0,CW,CH);var a=css("--ac"),t=css("--ts"),q=css("--tx"),l=css("--ln2");cx.lineWidth=1;cx.strokeStyle=l;cx.beginPath();cx.moveTo(10,CH-26);cx.lineTo(CW-10,CH-26);cx.stroke();
 L.forEach(function(x,i){var o=pos[i]||[CW/2,-20];x.x=o[0]+(x.X-o[0])*f;x.y=o[1]+(x.Y-o[1])*f;cx.globalAlpha=x.ok?1:.45;cx.fillStyle=x.ok?a:t;cx.beginPath();cx.arc(x.x,x.y,calc.r,0,7);cx.fill()});cx.globalAlpha=1;
 cx.setLineDash([5,4]);cx.strokeStyle=q;cx.lineWidth=1.5;cx.beginPath();cx.moveTo(calc.g,26);cx.lineTo(calc.g,CH-26);cx.stroke();cx.setLineDash([]);cx.font="600 13px Manrope,sans-serif";cx.fillStyle=q;cx.textAlign="center";var hw=cx.measureText(ln.t).width/2+6;cx.fillText(ln.t,Math.max(hw,Math.min(CW-hw,calc.g)),18);cx.font="500 12.5px Manrope,sans-serif";cx.fillStyle=t;cx.textAlign="left";cx.fillText(ln.l,10,CH-8);cx.textAlign="right";cx.fillText(ln.r,CW-10,CH-8);
 if(sel>=0){var s=L[sel];cx.strokeStyle=q;cx.lineWidth=2.5;cx.beginPath();cx.arc(s.x,s.y,calc.r+4,0,7);cx.stroke()}}
function move(first){cancelAnimationFrame(an);pos=first?[]:L.map(function(x,i){return calc.old?calc.old[i]:null});var t0=null;function fr(t){if(t0==null)t0=t;var f=still?1:Math.min(1,(t-t0)/520);f=1-Math.pow(1-f,3);paint(f);calc.old=L.map(function(x){return [x.x,x.y]});if(f<1)an=requestAnimationFrame(fr)}pos=pos.map(function(p){return p||[CW/2,-20]});an=requestAnimationFrame(fr)}
function tell(k){sel=k;var x=L[k],a=cur==="all",g=S[cur],d=Math.round(-x.dd*100),p=x.p,gg=a||g.last?0:g.g*1e5,mx=Math.max.apply(0,p.concat([gg])),q=p.filter(function(_,i){return a||i%3===0||i===p.length-1}),pt=q.map(function(v,i){return (i/Math.max(1,q.length-1)*380+4).toFixed(1)+" "+(84-v/mx*74).toFixed(1)}).join("L"),gy=84-gg/mx*74,wh=g&&g.last?"in year "+Math.max(1,Math.ceil(x.at/12)):"around "+(2026+Math.ceil(x.at/12));
 var hd=a?(x.sh?"Short by":"Everything is paid. Left over:"):g.last?(x.out?"The money runs out in":"It lasts. Left over:"):esc(g.end),bg=a?(x.sh?lk(x.sh):lk(x.v)):g.last&&x.out?"year "+Math.ceil(x.out/12):lk(x.v),ms=a?inn().filter(function(_,i){return !x.hit[i]}).map(function(k){return S[k].kl}):[],en=a?(x.sh?"Not fully paid: "+esc(ms.join(" and "))+".":""):g.last?(x.out?yrs(Math.round((x.n-x.out)/12*10)/10)+" too soon.":""):x.ok?esc(g.done)+lk(x.v-gg)+" left over.":"Short by <b>"+lk(gg-x.v)+"</b>.";
 $("lr").innerHTML='<p><b>Life number '+(k+1)+'.</b> '+(d>=35?'A brutal one':d>=22?'A rough ride':'A fairly calm life')+'. The worst fall was '+d+'%, '+wh+'. '+hd+'</p><div class="big sm2">'+bg+'</div><svg viewBox="0 0 388 90" class="spk" role="img" aria-label="How the money went in this life"><line x1="4" x2="384" y1="'+gy+'" y2="'+gy+'" stroke="var(--ts)" stroke-dasharray="4 4"/><path d="M'+pt+'" fill="none" stroke="var(--ac)" stroke-width="2.5"/></svg>'+(en?'<p>'+en+'</p>':'');var bd=$("lr").closest(".body");if(a)bd.scrollTop=bd.scrollHeight;paint(1)}
function pick(k){cur=k;sel=-1;$("lr").innerHTML="<p>Every dot has its own story. Pick one, or start here.</p>";lab();calc()}
["ls","ly","lg","las"].forEach(function(i){$(i).oninput=function(){calc()}});
cv.addEventListener("click",function(e){var r=cv.getBoundingClientRect(),x=(e.clientX-r.left)*CW/r.width,y=(e.clientY-r.top)*CH/r.height,b=-1,m=700;L.forEach(function(q,i){var d=(q.x-x)*(q.x-x)+(q.y-y)*(q.y-y);if(d<m){m=d;b=i}});if(b>=0&&$("lvn").classList.contains("off"))tell(b)});
$("lb").onclick=function(e){var b=e.target.closest("[data-p]");if(!b)return;var s=L.slice().sort(function(a,b){return a.s-b.s});tell(s[+b.dataset.p].k)};
$("lar").onclick=function(e){var b=e.target.closest("[data-mv]");if(!b)return;var k=b.dataset.g,d=+b.dataset.mv,n=Math.max(1,Math.min(10,due(k)+d));AG.add[k]=n-S[k].y;calc();var f=$("lar").querySelector('[data-g="'+k+'"][data-mv="'+d+'"]');if(f)f.focus()};
$("lar").onchange=function(e){var k=e.target.dataset.on;if(!k)return;if(!e.target.checked&&inn().length<2){e.target.checked=true;U.toast("lives","Keep at least one goal ticked.");return}AG.on[k]=e.target.checked;calc();$("lar").querySelector('[data-on="'+k+'"]').focus()};
$("lat").onclick=function(){if(calc.best==="+")$("las").value=+$("las").value+5000;else if(calc.best)AG.add[calc.best]=Math.min(10,due(calc.best)+1)-S[calc.best].y;calc()};
// --- your own goal, read by simple rules here; Mira would do this with the model
function form(h){$("lvs").classList.add("off");$("lvn").classList.remove("off");$("lnb").innerHTML=h;[].forEach.call($("lvk").children,function(b){b.setAttribute("aria-pressed",String(b.dataset.k==="new"))})}
function ask(){draft=null;$("lvq").textContent="What are you saving for?";$("lvd").textContent="Say it in your own words, with a rough cost and when.";form('<div class="bt"><button type="button" data-eg="Take my parents to Europe in 2029, around 8 lakh">Take my parents to Europe in 2029, around 8 lakh</button><button type="button" data-eg="My sister’s wedding in 3 years, 15 lakh">My sister’s wedding in 3 years, 15 lakh</button><button type="button" data-eg="Start a bakery, 12 lakh">Start a bakery, 12 lakh</button></div>')}
function read(t){var d=draft||{},m,r=t,f=function(re){var q=r.match(re);if(q)r=r.replace(q[0]," ");return q};
 if(m=f(/\b(?:by|in|before)?\s*(20\d\d)\b/i))d.y=+m[1]-2026;else if(m=f(/\b(?:in|within|after)?\s*(\d+(?:\.\d+)?)\s*(?:years?|yrs?|saal)\b/i))d.y=+m[1];
 if(m=f(/(?:₹|\brs\.?|\baround|\babout|\bfor)?\s*₹?\s*(\d[\d,]*(?:\.\d+)?)\s*(crores?|cr|lakhs?|lacs?|k|thousand)\b/i))d.a=parseFloat(m[1].replace(/,/g,""))*(/^c/i.test(m[2])?1e7:/^l/i.test(m[2])?1e5:1e3);
 else if(m=f(/(?:₹|\brs\.?)?\s*₹?\s*(\d[\d,]{4,})/i))d.a=+m[1].replace(/,/g,"");
 if(!d.n){var n=r.replace(/[,.;:!?]+/g," ").replace(/^\s*(?:i|we)?\s*(?:want|need|would like|plan|am saving|are saving|saving|save)?\s*(?:to|for)?\s+/i," ").replace(/\b(around|about|roughly|costs?|costing|by|in|for|worth|money)\s*$/i,"").replace(/\s+/g," ").trim().replace(/\s(around|about|by|in|for)$/i,"");if(n)d.n=n.charAt(0).toUpperCase()+n.slice(1,48)}
 return d}
function hear(t){var d=draft=read(t);$("lvq").textContent=d.n||"Your own goal";
 if(!d.n){$("lvd").textContent="What is it for?";form("");return}
 if(!d.a){$("lvd").textContent="Roughly how much would it cost today?";form('<div class="bt"><button type="button" data-eg="5 lakh">₹5 lakh</button><button type="button" data-eg="10 lakh">₹10 lakh</button><button type="button" data-eg="25 lakh">₹25 lakh</button></div>');return}
 if(!d.y){$("lvd").textContent="When would you like it?";form('<div class="bt"><button type="button" data-eg="in 2 years">In 2 years</button><button type="button" data-eg="in 4 years">In 4 years</button><button type="button" data-eg="in 7 years">In 7 years</button></div>');return}
 if(d.y<1||d.y>10){d.y=0;$("lvd").textContent="This demo looks 1 to 10 years ahead. When would you like it?";form("");return}
 if(d.a<5e4||d.a>5e7){d.a=0;$("lvd").textContent="This demo takes ₹50,000 to ₹5 crore. How much would it cost?";form("");return}
 d.y=Math.round(d.y*2)/2;d.t=d.a*Math.pow(INF,d.y);$("lvd").textContent="Did I get this right?";
 form('<div class="sg"><div class="lgr"><span>Cost today</span><b>'+lw(d.a)+'</b></div><div class="lgr"><span>When</span><b>in '+yrs(d.y)+'</b></div><div class="lgr"><span>Cost by then, prices up 6% a year</span><b>'+lk(d.t)+'</b></div></div><div class="bt"><button type="button" class="go" data-yes>Yes, show me</button><button type="button" data-redo>Start again</button></div>')}
function add(){var d=draft,g=d.t/1e5,st=g<4?.1:g<20?.5:1,r=function(v){return +(Math.round(v/st)*st).toFixed(1)},c=d.n.length>18?d.n.slice(0,17).trim()+"…":d.n;S.own={c:c,n:"“"+d.n+"”",q:d.n+": will we get there?",now:0,s:Math.max(1000,Math.min(5e4,Math.round(d.t*.85/(d.y*12)/1000)*1000)),y:d.y,g:r(g),gr:[Math.max(st,r(g*.4)),r(g*2),st],l:["SIP each month","When","The cost by then"],line:"The cost",ok:"Lives that get there",end:"The money ends at",done:"It is paid for, with ",kl:d.n};delete AG.on.own;delete AG.add.own;
 var o=$("lvk").querySelector('[data-k="own"]');if(!o){o=document.createElement("button");o.type="button";o.dataset.k="own";$("lvk").insertBefore(o,$("lvk").querySelector('[data-k="all"]'))}o.textContent=c;draft=null;pick("own");U.toast("lives","Added. It is in “All together” too.")}
$("lvk").onclick=function(e){var b=e.target.closest("[data-k]");if(!b)return;if(b.dataset.k==="new")ask();else pick(b.dataset.k)};
$("lnb").onclick=function(e){var b=e.target.closest("button");if(!b)return;if(b.dataset.eg)hear(b.dataset.eg);else if("yes" in b.dataset)add();else ask()};
$("lvi").removeAttribute("readonly");
$("lvg").onclick=function(){var t=$("lvi").value.trim();$("lvi").value="";if(!t){U.toast("lives","Type a goal, such as “a trip in 2028, 3 lakh”.");return}if(!draft&&!/\d/.test(t)){for(var k in S)if(k!=="own"&&t.toLowerCase().indexOf(k)>=0){pick(k);return}if(/together|all of|everything/i.test(t)){pick("all");return}}hear(t)};
document.addEventListener("click",function(e){if(e.target.dataset&&e.target.dataset.th)setTimeout(function(){paint(1)},30)});
lab();calc(true);
})();
