// ---------- two more things to try: the drawer, and just say it. Scripted, no AI model. ----------
(function(){
var $=function(i){return document.getElementById(i)},still=matchMedia("(prefers-reduced-motion:reduce)").matches;
function inr(n){var t=String(Math.round(n)),l=t.slice(-3),h=t.slice(0,-3);if(h)l=h.replace(/\B(?=(\d\d)+$)/g,",")+","+l;return "₹"+l}
var B=[["port","Portfolio"],["vault","Vault"],["prop","Gold and property"],["ask","One question"],["out","Left out"]];
var P=[["CAMS statement","PDF","#DCFCE7","port","Rohan. 14 new transactions"],["Health policy","PDF","#DBEAFE","vault","Meera. Renews 4 March, reminder set"],["Jewellery bill","Photo","#FEF3C7","ask","18.4 g, 22k. No name on it"],["Sale deed","PDF","#EDE9FE","prop","Whitefield flat"],["FD receipt","Photo","#DBEAFE","vault","Suresh. Matures 29 March, reminder set"],["Nominee letter","PDF","#DCFCE7","vault","Suresh. Matched to the gold fund"],["CAMS statement","PDF, again","#EEEEEE","out","Same as the first one"],["Gains report","PDF","#FFE4E6","vault","Rohan. Kept with tax papers"],["Loan statement","PDF","#EDE9FE","prop","Home loan on the Whitefield flat"],["PAN card","Photo","#FFE4E6","vault","Rohan. Number hidden"],["Electricity bill","PDF","#EEEEEE","out","Not a money paper we keep"],["Dark photo","Photo","#EEEEEE","out","Too blurred to read"]];
var ti=[-5,3,-3,4,-4,5,-2,3,-4,2,-3,4],run=0;
function card(p,i){return '<div class="pp" data-k="'+i+'" style="background:'+p[2]+';transform:rotate('+ti[i]+'deg)"><b>'+p[0]+'</b><small>'+p[1]+'</small></div>'}
function reset(){run++;$("pl").innerHTML=P.map(card).join("");$("bins").innerHTML="";$("dgo").hidden=false;$("dundo").hidden=true}
function move(c,to,i,note){var a=c.getBoundingClientRect();c.querySelector("small").textContent=note;to.appendChild(c);to.classList.add("f");if(still||!a.width)return;var b=c.getBoundingClientRect();c.animate([{transform:"translate("+(a.left-b.left)+"px,"+(a.top-b.top)+"px) rotate("+ti[i]+"deg)"},{transform:"none"}],{duration:420,easing:"cubic-bezier(.2,.8,.2,1)"})}
$("dgo").onclick=function(){var me=++run,i=0;$("dgo").hidden=true;$("bins").innerHTML=B.map(function(b){return '<div class="bin" data-b="'+b[0]+'"><h4>'+b[1]+'</h4></div>'}).join("");
 (function next(){if(me!==run)return;if(i>=P.length){$("dundo").hidden=false;$("dres").innerHTML='<p><b>9 papers are ready, 3 are left out.</b> The jewellery bill has no name. Whose is it?</p><div class="bt">'+["Meera","Suresh","Rohan"].map(function(n){return '<button type="button" data-w="'+n+'">'+n+"’s</button>"}).join("")+'</div>';if(P[2][3]==="ask")return;return}
  var p=P[i];$("dres").innerHTML="<p>Reading paper "+(i+1)+" of 12: "+p[0]+"</p>";move(document.querySelector('#pl [data-k="'+i+'"]'),document.querySelector('[data-b="'+p[3]+'"]'),i,p[4]);i++;setTimeout(next,still?0:260)})()};
$("dres").addEventListener("click",function(e){var w=e.target.dataset.w,y=e.target.dataset.y;if(w){var c=document.querySelector('#bins [data-k="2"]'),q=document.querySelector('[data-b="ask"]');move(c,document.querySelector('[data-b="prop"]'),2,w+". 18.4 g, 22k gold");q.remove();$("dres").innerHTML='<p><b>9 papers sorted for 3 people, with 2 reminders.</b> Nothing is saved yet.</p><div class="bt"><button type="button" class="go" data-y="1">Yes, save all 9</button></div>'}
 if(y)$("dres").innerHTML='<div class="big">Drawer empty</div><p>9 papers saved in their places. You can still undo everything.</p>'});
$("dundo").onclick=function(){reset();$("dres").innerHTML="<p>Everything is back in the drawer. Nothing was kept.</p>"};
reset();
// --- just say it
var EX=["This is my statement, upload it","Kal Mummy ke liye 10 gram gold liya 1.42 lakh mein","Remind me 5 days before my SIP date","Where do I change Papa's nominee?","Note: Alpha Flexi Cap is for Aarav's college","Sell my gold fund"];
$("sch").innerHTML=EX.map(function(x){return '<button type="button">'+x+'</button>'}).join("");
$("sch").onclick=function(e){if(e.target.tagName==="BUTTON"){$("sin").value=e.target.textContent;say()}};
function who(s){return /mummy|mother|mom|meera|maa\b/i.test(s)?"Meera":/papa|father|dad|suresh/i.test(s)?"Suresh":"Rohan (you)"}
function day(o){var d=new Date();d.setDate(d.getDate()+o);return d.toLocaleDateString("en-IN",{day:"numeric",month:"short",year:"numeric"})}
function box(a){return '<div class="edt">'+a.map(function(r){return '<div'+(r[2]?' class="w"':'')+'><small>'+r[0]+'</small><b></b></div>'}).join("")+'</div>'}
function out(h,a,btn){var r=$("sres");r.innerHTML="<p><b>"+h+"</b></p>"+(a?box(a):"")+(btn?'<div class="bt"><button type="button" class="go" data-ok="1">'+btn+'</button></div>':"");if(a)[].forEach.call(r.querySelectorAll(".edt b"),function(x,i){x.textContent=a[i][1]})}
function say(){var s=$("sin").value,m,g;
 if(/\b(sell|redeem|withdraw|transfer|bech|buy)\b/i.test(s)&&!/bought|kharid/i.test(s))return out("I can’t buy, sell or move money. I can show the tax, the exit load and where to do it yourself.");
 if(/delete|close my account|hata do/i.test(s))return out("You do this one yourself. I would open the right page and stop there.",[["Opens","The page with the delete button"]]);
 if((g=/(\d+(?:\.\d+)?)\s*(?:g\b|gm|gram)/i.exec(s))&&/gold|sona/i.test(s)){var k=/\b(24|22|18|14)\s*(?:k\b|kt|karat|carat)/i.exec(s),rest=s.replace(g[0],"").replace(k?k[0]:"",""),p=/(?:₹|rs\.?\s*)?([\d,]+(?:\.\d+)?)\s*(lakh|lac|crore|k\b|thousand|hazaa?r)?/i.exec(rest),v=p?parseFloat(p[1].replace(/,/g,""))*(/^l/i.test(p[2]||"")?1e5:/^c/i.test(p[2]||"")?1e7:p[2]?1e3:1):0;
  return out("Is this right? I have filled the Add Gold form.",[["For",who(s)],["What","Gold, "+g[1]+" g"],["When",/yesterday|\bkal\b/i.test(s)?day(-1):/today|\baaj\b/i.test(s)?day(0):"Please tell me",!/yesterday|\bkal\b|today|\baaj\b/i.test(s)],["Paid",v?inr(v):"Please tell me",!v],["Purity",k?k[1]+"k":"24k or 22k?",!k]],"Add it")}
 if(/statement|\bcas\b/i.test(s)&&/upload|add|daal|import|this is/i.test(s))return out("Drop the file here and I will do the rest.",[["I will check","Whose it is"],["I will skip","What you already have"],["I will show","What is new"],["You will say","Yes or no"]]);
 if(/remind|yaad/i.test(s)){m=/(\d+)\s*(?:days?|din)/i.exec(s);return out("Set this reminder?",[["What",/sip/i.test(s)?"SIP date":"Please tell me",!/sip/i.test(s)],["When",m?m[1]+" days before":"How many days before?",!m]],"Set it")}
 if(/where|kahan|how do i|show me/i.test(s))return out("Follow the pointer.",[["Page",/nominee/i.test(s)?"Folio health":/tax/i.test(s)?"Tax & Gains":/statement/i.test(s)?"Add data":"Please say what you are looking for",!/nominee|tax|statement/i.test(s)],["For",who(s)]],/nominee|tax|statement/i.test(s)?"Take me there":"");
 if((m=/^\s*note\s*:?\s*(.+)/i.exec(s)))return out("Save this in your Journal?",[["Note",m[1]]],"Save it");
 out("This small demo does not know that one. The real Mira would ask you one question instead of guessing.")}
$("sgo").onclick=say;$("sin").onkeydown=function(e){if(e.key==="Enter")say()};
$("sres").addEventListener("click",function(e){if(e.target.dataset.ok){$("sres").innerHTML='<div class="big">Done</div><p>In the real app this would now be saved.</p><div class="bt"><button type="button" data-un="1">Undo</button></div>'}else if(e.target.dataset.un)$("sres").innerHTML="<p>Taken back. Nothing was kept.</p>"});
say();
// --- check before I press
var OR=[["Sell ₹2 lakh of a fund",["Redeem",["Fund","Alpha Flexi Cap"],["Plan","Direct"],["Amount","₹2,00,000"]],"You would receive about ₹1,98,867",["The folio is Rohan’s and it has enough units.","₹380 exit load. ₹38,000 of this is less than a year old, and ₹21,000 of that turns one year old on 2 January.","About ₹753 tax, on the newer units.","Your note from June 2024: “This one is for Aarav’s college.”"]],
["Buy ₹50,000 of a fund",["Buy",["Fund","Beacon Large Cap"],["Plan","Regular"],["Amount","₹50,000"]],"This is the regular plan. You hold the direct one.",["Same fund, two plans. The regular plan costs 1.62% a year and the direct plan 0.71%.","On ₹50,000 that is about ₹455 more in the first year.","The money would go into a new folio, not your existing one."]],
["Start a ₹5,000 SIP",["Start SIP",["Fund","Crest Mid Cap"],["Plan","Direct"],["Date","5th of each month"]],"The 5th is already your family’s heavy day",["₹65,300 leaves on 5 January. This would make it ₹70,300.","You already hold this fund, in the same plan.","Exit load, if you sell within a year: 1%."]],
["Show a payment page",["Payment",["Card","•••• •••• ••••"],["OTP","Hidden"]],"I have not read this one",["It shows a card number and an OTP box. I never need those.","Go back one step and show me the order screen."]]];
function ord(i){var o=OR[i];[].forEach.call($("och").children,function(b,j){b.setAttribute("aria-pressed",String(i===j))});$("otk").innerHTML='<div class="frm tk"><h6>'+o[1][0]+'</h6>'+o[1].slice(1).map(function(r){return '<div><small>'+r[0]+'</small><i>'+r[1]+'</i></div>'}).join("")+'</div>';$("ors").innerHTML='<div class="big sm2">'+o[2]+'</div><ul>'+o[3].map(function(x){return '<li>'+x+'</li>'}).join("")+'</ul>'+(i<3?'<p class="fine">Facts, not advice. You decide.</p>':'')}
$("och").innerHTML=OR.map(function(o,i){return '<button type="button" data-o="'+i+'">'+o[0]+'</button>'}).join("");$("och").onclick=function(e){if(e.target.dataset.o)ord(+e.target.dataset.o)};ord(0);
// --- idea board, saved in this browser and added to the answer sheet
var K="mira-plan-ideas",V={};try{V=JSON.parse(localStorage.getItem(K)||"{}")||{}}catch(x){}
function paint(){[].forEach.call(document.querySelectorAll(".idea"),function(a){[].forEach.call(a.querySelectorAll("button"),function(b){b.setAttribute("aria-pressed",String(V[a.dataset.i]===b.dataset.v))})})}
window.miraIdeas=function(){var L=[];["Love it","Maybe","No"].forEach(function(v){var n=[].filter.call(document.querySelectorAll(".idea"),function(a){return V[a.dataset.i]===v}).map(function(a){return a.dataset.n});if(n.length)L.push("  "+v+": "+n.join(", "))});return L.length?["Ideas"].concat(L):["Ideas","  No pick"]};
["ideaboard","maybeboard"].forEach(function(B){$(B).addEventListener("click",function(e){var v=e.target.dataset.v;if(!v)return;var i=e.target.closest(".idea").dataset.i;if(V[i]===v)delete V[i];else V[i]=v;try{localStorage.setItem(K,JSON.stringify(V))}catch(x){}paint();window.miraBuild(false)})});
paint();window.miraBuild(false);
})();
