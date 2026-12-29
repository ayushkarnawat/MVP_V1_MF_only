// ---------- two things to try: a chart you can circle, and a pitch you can check. No AI model runs here. ----------
(function(){
var $=function(i){return document.getElementById(i)};
function inr(n){var a=Math.abs(Math.round(n)),t=String(a),l=t.slice(-3),h=t.slice(0,-3);if(h)l=h.replace(/\B(?=(\d\d)+$)/g,",")+","+l;return (n<0?"−":"")+"₹"+l}
// --- circle
var W=880,H=330,P=46,n=60,seed=11;function rnd(){seed=(seed*16807)%2147483647;return seed/2147483647}
var L=[["Alpha Flexi Cap","#16A34A",240000,.0060],["Beacon Large Cap","#2563EB",205000,.0042],["Foxtrot Gold","#C2410C",150000,.0050]].map(function(s,k){var v=s[2],o=[];for(var i=0;i<n;i++){v*=1+s[3]+(rnd()-.5)*.018;if(k===0&&i>=31&&i<37)v*=.972;if(k===1&&i>=14&&i<18)v*=.98;if(k===2&&i>=43&&i<48)v*=.978;o.push(v)}return{n:s[0],c:s[1],v:o}});
var all=[].concat.apply([],L.map(function(l){return l.v})),lo=Math.min.apply(0,all)*.97,hi=Math.max.apply(0,all)*1.02,X=function(i){return P+i*(W-P-20)/(n-1)},Y=function(v){return H-30-(v-lo)/(hi-lo)*(H-50)};
var d0=Date.UTC(2025,10,3);function day(i){return new Date(d0+i*7*864e5).toLocaleDateString("en-IN",{day:"numeric",month:"short",year:"numeric",timeZone:"UTC"})}
var svg=$("cz"),pts=[],on=false,cur=null;
svg.innerHTML=[0,1,2,3].map(function(k){var v=lo+(hi-lo)*(k+.5)/4;return '<line x1="'+P+'" x2="'+(W-20)+'" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="var(--line)"/><text x="2" y="'+(Y(v)+4)+'">'+(v/1e5).toFixed(1)+' L</text>'}).join("")+[0,15,30,45,59].map(function(i){return '<text x="'+X(i)+'" y="'+(H-8)+'" text-anchor="'+(i===59?"end":"middle")+'">'+day(i).replace(/^\d+ /,"")+'</text>'}).join("")+'<g id="czh"></g>'+L.map(function(l){return '<path fill="none" stroke-width="2.6" stroke="'+l.c+'" d="M'+l.v.map(function(v,i){return X(i).toFixed(1)+" "+Y(v).toFixed(1)}).join("L")+'"/>'}).join("")+'<path id="czl" fill="rgba(34,197,94,.14)" stroke="#22C55E" stroke-width="3.5" stroke-linecap="round"/>';
$("czk").innerHTML=L.map(function(l,i){return '<button type="button" data-l="'+i+'" aria-pressed="false"><span style="color:'+l.c+'">●</span> '+l.n+'</button>'}).join("");
function inside(x,y){var c=false;for(var i=0,j=pts.length-1;i<pts.length;j=i++){var a=pts[i],b=pts[j];if((a[1]>y)!==(b[1]>y)&&x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])c=!c}return c}
function move(v,a,b){var pk=a,best=[0,a,b],tr=a,up=[0,a,b];for(var i=a;i<=b;i++){if(v[i]>v[pk])pk=i;var d=v[i]/v[pk]-1;if(d<best[0])best=[d,pk,i];if(v[i]<v[tr])tr=i;var u=v[i]/v[tr]-1;if(u>up[0])up=[u,tr,i]}return Math.abs(best[0])>=.6*up[0]?best:up}
function read(){var xs=pts.map(function(p){return p[0]}),ys=pts.map(function(p){return p[1]}),x0=Math.min.apply(0,xs),x1=Math.max.apply(0,xs),y0=Math.min.apply(0,ys),y1=Math.max.apply(0,ys),a=-1,b=-1;for(var i=0;i<n;i++)if(X(i)>=x0&&X(i)<=x1){if(a<0)a=i;b=i}
 if(a<0||b-a<1||pts.length<8){$("czr").innerHTML="<p>That was too small to read. Try a larger circle, or use the sliders.</p>";return}
 var sc=L.map(function(l,k){var m=move(l.v,a,b),q=0;for(var i=a;i<=b;i++)if(inside(X(i),Y(l.v[i])))q++;var t=Infinity,u=-Infinity;for(i=m[1];i<=m[2];i++){t=Math.min(t,Y(l.v[i]));u=Math.max(u,Y(l.v[i]))}
  return [q/(b-a+1)*.8+1.2*(1-Math.min(1,Math.abs((t+u)/2-(y0+y1)/2)/((y1-y0)/2)))+.5*(1-Math.min(1,Math.abs((X(m[1])+X(m[2]))/2-(x0+x1)/2)/((x1-x0)/2)))+Math.min(1,(u-t+20)/(y1-y0)),k,m]}).sort(function(p,q){return q[0]-p[0]});
 show(sc[0][1],sc[0][2][1],sc[0][2][2],sc[0][0]-sc[1][0]<.35)}
function show(k,a,b,sure){if(b<=a)b=a+1;cur=[k,a,b];var l=L[k],v0=l.v[a],v1=l.v[b],dv=v1-v0;[].forEach.call($("czk").children,function(x,i){x.setAttribute("aria-pressed",String(i===k))});$("cza").value=a;$("czb").value=b;$("czav").textContent=day(a);$("czbv").textContent=day(b);
 $("czh").innerHTML='<rect x="'+X(a)+'" y="12" width="'+(X(b)-X(a))+'" height="'+(H-42)+'" fill="#22C55E" opacity=".12"/><circle cx="'+X(a)+'" cy="'+Y(v0)+'" r="6" fill="'+l.c+'"/><circle cx="'+X(b)+'" cy="'+Y(v1)+'" r="6" fill="'+l.c+'"/>';
 var back=-1;for(var i=b+1;i<n;i++)if(l.v[i]>=v0){back=i;break}
 $("czr").innerHTML='<p>'+l.n+', '+day(a)+' to '+day(b)+'</p><div class="big" style="color:'+(dv<0?"var(--red)":"var(--accent)")+'">'+(dv>0?"+":"")+inr(dv)+' <span style="font-size:18px">('+(dv/v0*100).toFixed(1).replace("-","−")+'%)</span></div><p>It went from '+inr(v0)+' to '+inr(v1)+'.'+(dv<0?(back>0?' It was back to the earlier value by '+day(back)+'.':' It had not come back by the end of this chart.'):'')+'</p>'+(sure?'<p><b>Two lines are close here.</b> Tap the other name above if I picked the wrong one.</p>':'')}
function pos(e){var r=svg.getBoundingClientRect();return [(e.clientX-r.left)*W/r.width,(e.clientY-r.top)*H/r.height]}
function path(){$("czl").setAttribute("d",pts.length>1?"M"+pts.map(function(p){return p[0].toFixed(1)+" "+p[1].toFixed(1)}).join("L"):"")}
svg.addEventListener("pointerdown",function(e){on=true;pts=[pos(e)];try{svg.setPointerCapture(e.pointerId)}catch(x){}});
svg.addEventListener("pointermove",function(e){if(on){pts.push(pos(e));path()}});
function up(){if(on){on=false;read()}}svg.addEventListener("pointerup",up);svg.addEventListener("pointercancel",up);
$("czk").onclick=function(e){var b=e.target.closest("button");if(b){var k=+b.dataset.l,r=cur||[0,30,37];show(k,r[1],r[2])}};
$("cza").oninput=$("czb").oninput=function(){var a=+$("cza").value,b=+$("czb").value;show(cur?cur[0]:0,Math.min(a,b),Math.max(a,b))};
$("cze").onclick=function(){var l=L[0].v,a=30,b=37,cx=(X(a)+X(b))/2,cy=(Y(l[a])+Y(l[b]))/2;pts=[];for(var i=0;i<=40;i++){var t=i/40*6.4;pts.push([cx+Math.cos(t)*(62+Math.sin(t*3)*5),cy+Math.sin(t)*(48+Math.cos(t*2)*5)])}path();read()};
// --- pitch
function fv(p,y,r,t){var s=0;for(var k=0;k<y;k++)s+=p*Math.pow(1+r,t-k);return s}
function irr(p,y,g,t){var a=-.5,b=1;for(var i=0;i<80;i++){var m=(a+b)/2;if(fv(p,y,m,t)<g)a=m;else b=m}return a}
var ids=["pp","py","pg","pend","pr"];
function calc(){var p=+$("pp").value,y=+$("py").value,g=+$("pg").value,t=Math.max(y,+$("pend").value),r=+$("pr").value/100,paid=p*y,i=irr(p,y,g,t),o=fv(p,y,r,t),mx=Math.max(paid,g,o);
 $("ppv").textContent=inr(p);$("pyv").textContent=y+(y>1?" years":" year");$("pgv").textContent=inr(g);$("ptv").textContent="year "+t;$("prv").textContent=(r*100).toFixed(1)+"%";
 $("pres").innerHTML='<p>You pay '+inr(paid)+' in all and get '+inr(g)+' at the end of year '+t+'. That works out to</p><div class="big">'+(i*100).toFixed(1).replace("-","−")+'% a year</div><div class="hb">'+[["You pay",paid,"var(--muted)"],["Plan pays",g,"#22C55E"],["At "+(r*100).toFixed(1)+"%",o,"#2563EB"]].map(function(b){return '<div><span>'+b[0]+'</span><i><u style="width:'+b[1]/mx*100+'%;background:'+b[2]+'"></u></i><b>'+inr(b[1])+'</b></div>'}).join("")+'</div>'}
ids.forEach(function(i){$(i).oninput=calc});
function amt(s){var m=/([\d,.]+)\s*(lakh|lac|l\b|crore|cr\b|k\b|hazaar|hazar|thousand)?/i.exec(s);if(!m)return 0;var v=parseFloat(m[1].replace(/,/g,"")),u=(m[2]||"").toLowerCase();return v*(/^l/.test(u)?1e5:/^c/.test(u)?1e7:/^(k|h|t)/.test(u)?1e3:1)}
var M="(?:₹|rs\\.?|inr)?\\s*([\\d,.]+\\s*(?:lakhs?|lacs?|crores?|cr|k|thousand|hazaa?r)?)";
$("pc").onclick=function(){var s=$("ptxt").value,o=[],a=new RegExp("(?:pay|invest|premium|deposit|bharo|jama)[^\\d₹]{0,25}"+M+"[^\\d]{0,30}?(?:year|yr|saal|annual)[^\\d]{0,20}?(\\d{1,2})\\s*(?:years?|yrs?|saal)","i").exec(s),g=new RegExp("(?:get|receive|payout|maturity|milega|milenge)[^\\d₹]{0,25}"+M,"i").exec(s),t=/(?:(?:in|after|at|end of)\s*(?:the\s*)?year\s*(\d{1,2}))|(?:(?:after|in|baad)\s*(\d{1,2})\s*(?:years?|saal))|(\d{1,2})(?:th|st|nd|rd)\s*year|(\d{1,2})\s*saal\s*(?:baad|mein)/i.exec(s);
 if(a&&g&&t){$("pp").value=amt(a[1]);$("py").value=+a[2];$("pg").value=amt(g[1]);$("pend").value=+(t[1]||t[2]||t[3]||t[4]);calc();o.push(["ok","✓","The return","Worked out below from the amounts and years in the message."])}else o.push(["q","?","The return","I could not find all of: yearly amount, years paid, final amount, final year. Set them with the sliders."]);
 [[/guarant|pakka|assured/i,"Guaranteed","Ask which page of the policy or offer document says what is guaranteed."],[/double|dugna|triple/i,"Doubles your money","A total, not a yearly return. Look at the yearly figure below."],[/tax[\s-]*free|no tax/i,"Tax free","It depends on the product, the premium and the cover. Ask which rule applies."],[/today|only till|last date|closes|limited|jaldi|aaj hi/i,"Limited time","Ask for the closing date in writing."],[/(\d{1,2}(?:\.\d+)?)\s*%/,"A percentage","Ask if it is a yearly return, over which years, and after costs."],[/no (?:charge|cost|fee|risk)/i,"No charges or no risk","Ask for the page that lists every charge and risk."]].forEach(function(c){if(c[0].test(s))o.push(["q","?",c[1],c[2]])});
 if(!/ARN|INA|INH|IRDA|registration/i.test(s))o.push(["nn","–","The seller","No registration number in the message. Ask for one."]);else o.push(["ok","i","The seller","There is a number to look up. The real feature checks it against the register."]);
 $("pcl").innerHTML=o.map(function(c){return '<div class="cl"><span class="ck '+c[0]+'">'+c[1]+'</span><div><b>'+c[2]+'</b><p>'+c[3]+'</p></div></div>'}).join("")};
calc();$("pc").click();$("cze").click();
})();
