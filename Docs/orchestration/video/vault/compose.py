"""Composes the three silent Vault tutorials in the style of the CAMS "Look 2" video.

Run capture.py first, then: python compose.py <capture-dir> <out-dir> [name ...]
`--stills <dir>` writes sample frames instead of videos. All people, folios and mail are
invented; the CAMS and KFintech forms are the real public pages (never submitted);
the Gmail screens are drawn illustrations.
"""
import json, shutil, subprocess, sys
from pathlib import Path
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

FPS = 24
ADDRESS = "statements+r7k2q9@in.unifolio.example"
QUERY = "from:(camsonline.com OR kfintech.com OR nsdl.co.in OR cdslindia.com) has:attachment"
HELP = "With forwarding on, it reaches your vault by itself. Otherwise, upload it here and type the same password."


def k(t, scene, caption, step=0, **extra):
    return dict(t=t, scene=scene, caption=caption, step=step, **extra)


def tail(name, sender):
    """Inbox, upload and done scenes shared by both registrar videos."""
    return [
        k(37, "inbox", f"{name} emails your statement. Download the PDF.", 3, cur=[640, 300], open=False, sender=sender),
        k(40.5, "inbox", f"{name} emails your statement. Download the PDF.", 3, cur=[858, 440], open=True, click=True, sender=sender,
          call=["ATTACHMENT", "Download the PDF", 940, 420]),
        k(46, "inbox", "It opens with the password you chose.", 3, cur=[858, 440], open=True, sender=sender,
          call=["PASSWORD", "The one you set on " + name, 940, 420]),
        k(52, "upload", HELP, 4, cur=[640, 262], filled=0),
        k(55, "upload", HELP, 4, cur=[640, 378], filled=1, call=["PDF PASSWORD", "Same one you set on " + name, 925, 352]),
        k(58, "upload", HELP, 4, cur=[640, 486], filled=2, click=True),
        k(59.5, "done", "That is it. Your statement is filed in your Vault.", 4, cur=[1000, 560]),
    ]


def registrar_intro(name, domain):
    return [
        k(0, "title", f"Here is how to get your Statement of Account from {name}, in four steps.", 0,
          heading=f"Get your statement from {name}", chips=["Request", "Fill the form", "Inbox", "Back to Unifolio"]),
        k(4, "request", f"Press Request Statement on {name}. The official {name} website opens in a new tab.", 1, cur=[760, 520], name=name, domain=domain),
        k(7.4, "request", f"Press Request Statement on {name}. The official {name} website opens in a new tab.", 1, cur=[640, 428], click=True, name=name, domain=domain),
    ]


def cams_video():
    a = "Choose the mutual fund. Enter your folio number and the email registered with it."
    b = "Choose Since inception and PDF."
    c = "Set a password and remember it. Then submit."
    shot = lambda t, img, cap, call=None, zoom=1.45, step=2, **e: k(t, "shot", cap, step, img=f"cams_{img}", zoom=zoom,
                                                                    call=call, tab=1, url="camsonline.com/Investors/Statements/Single-Folio-Account-Statement", **e)
    keys = registrar_intro("CAMS", "camsonline.com") + [
        shot(9, "open", "If a banner covers the form, close it first.", zoom=0.9, step=1, at=[1017, 392]),
        shot(11.5, "open", "If a banner covers the form, close it first.", ["POP-UP", "Close it with the × first", 900, 150], zoom=0.9, step=1, at=[1017, 392], click=True),
        shot(13, "fundlist", a, ["MUTUAL FUND", "Choose your fund house", 60, 470], zoom=1.35, click=True),
        shot(16, "fund", a, ["MUTUAL FUND", "Choose your fund house", 60, 470], zoom=1.35),
        shot(18.5, "folio0", a, ["FOLIO NO", "Your folio number", 60, 470]),
        shot(19.5, "folio1", a, ["FOLIO NO", "Your folio number", 60, 470]),
        shot(20.5, "folio2", a, ["FOLIO NO", "Your folio number", 60, 470]),
        shot(22, "email0", a, ["EMAIL", "The one registered with your fund", 60, 470]),
        shot(23, "email1", a, ["EMAIL", "The one registered with your fund", 60, 470]),
        shot(24, "email2", a, ["EMAIL", "The one registered with your fund", 60, 470]),
        shot(25.5, "period", b, ["PERIOD", "Since inception", 60, 470], click=True),
        shot(28, "pdf", b, ["STATEMENT FORMAT", "PDF", 60, 470], click=True),
        shot(29.5, "password0", c, ["PASSWORD", "8 to 15 characters, with a capital, a number and one of @ # $ * _", 60, 440]),
        shot(30.5, "password1", c, ["PASSWORD", "8 to 15 characters, with a capital, a number and one of @ # $ * _", 60, 440]),
        shot(31.5, "password2", c, ["PASSWORD", "8 to 15 characters, with a capital, a number and one of @ # $ * _", 60, 440]),
        shot(33, "confirm0", c, ["CONFIRM PASSWORD", "Type it again", 60, 470]),
        shot(33.8, "confirm2", c, ["CONFIRM PASSWORD", "Type it again", 60, 470]),
        shot(35.2, "submit", c, ["SUBMIT", "Press Submit", 60, 470], click=True),
    ] + tail("CAMS", "CAMS")
    return 64, keys


def kfin_video():
    a = "Choose Folio and PDF."
    b = "Select the fund and enter your folio number."
    c = "Set a password and remember it. Fill in the security check, then submit."
    shot = lambda t, img, cap, call=None, zoom=1.45, step=2, **e: k(t, "shot", cap, step, img=f"kfin_{img}", zoom=zoom,
                                                                    call=call, tab=1, url="mfs.kfintech.com/investor/General/AccountStatement", **e)
    side = lambda label, text: [label, text, 930, 300]
    keys = registrar_intro("KFintech", "mfs.kfintech.com") + [
        shot(9, "form", "The Account Statement page opens.", zoom=0.95, step=1, at=[720, 330]),
        shot(13, "folio_mode", a, side("BASED ON", "Folio"), click=True),
        shot(15.5, "pdf", a, side("TYPE", "PDF"), click=True),
        shot(17.5, "from", b, side("FROM DATE", "The start of the period you want")),
        shot(19.5, "to", b, side("TO DATE", "Today")),
        shot(21.5, "fund", b, side("SELECT FUND", "Choose your fund house"), click=True),
        shot(24, "folio0", b, side("FOLIO NUMBER", "Your folio number")),
        shot(25, "folio1", b, side("FOLIO NUMBER", "Your folio number")),
        shot(26, "folio2", b, side("FOLIO NUMBER", "Your folio number")),
        shot(27.5, "password0", c, side("PASSWORD", "Choose one you will remember")),
        shot(28.5, "password2", c, side("PASSWORD", "Choose one you will remember")),
        shot(30, "confirm0", c, side("RE-ENTER PASSWORD", "Type it again")),
        shot(31, "confirm2", c, side("RE-ENTER PASSWORD", "Type it again")),
        shot(32.5, "captcha", c, side("SECURITY CHECK", "Type the characters in the picture")),
        shot(35, "submit", c, side("SUBMIT", "Press Submit"), click=True),
    ] + tail("KFintech", "KFintech")
    return 62, keys


def gmail_video():
    s = lambda t, scene, cap, step, **e: k(t, scene, cap, step, **e)
    c1 = "In Gmail: Settings, See all settings, Forwarding and POP/IMAP, Add a forwarding address."
    c2 = "Copy Gmail's confirmation code from Unifolio, paste it in Gmail and press Verify."
    c3 = "Paste the search text in Gmail's search box, then press Create filter."
    c4 = "Tick Forward it to, choose your vault address, then press Create filter."
    keys = [
        s(0, "title", "Here is how to send new statements to your Vault by themselves.", 0, heading="Set up forwarding in Gmail",
          chips=["Add address", "Confirm code", "Create filter", "Done"]),
        s(3.5, "gm_settings", c1, 1, modal=0, cur=[560, 232], call=["SETTINGS", "Forwarding and POP/IMAP", 900, 190]),
        s(6, "gm_settings", c1, 1, modal=0, cur=[430, 330], click=True, call=["FIRST", "Add a forwarding address", 900, 310]),
        s(8, "gm_settings", c1, 1, modal=1, cur=[640, 372], call=["PASTE", "Your vault address", 900, 340]),
        s(10.5, "gm_settings", c1, 1, modal=1, cur=[736, 442], click=True),
        s(12, "code", c2, 2, cur=[700, 520]),
        s(15, "code", c2, 2, cur=[640, 426], click=True, call=["CODE", "Copy it", 900, 400]),
        s(20, "gm_verify", c2, 2, filled=False, cur=[560, 350], call=["PASTE", "The code from Unifolio", 900, 320]),
        s(22.5, "gm_verify", c2, 2, filled=True, cur=[781, 350], click=True),
        s(25, "gm_verify", "Keep Disable forwarding selected. The filter forwards only statements.", 2, filled=True, cur=[330, 452],
          call=["KEEP", "Disable forwarding", 900, 430]),
        s(28, "gm_search", c3, 3, panel=0, cur=[600, 190], call=["SEARCH", "Paste the search text", 900, 250]),
        s(32, "gm_search", c3, 3, panel=0, cur=[905, 190], click=True),
        s(36, "gm_search", c4, 3, panel=1, cur=[310, 342], click=True, call=["TICK", "Forward it to", 900, 320]),
        s(40, "gm_search", c4, 3, panel=2, cur=[800, 470], click=True),
        s(44, "done", "That is it. New statements reach your Vault. Older ones are not forwarded; forward them by hand.", 4,
          cur=[1000, 560], gmail=True),
    ]
    return 50, keys


VIDEOS = {"cams-soa": (cams_video, 21), "kfintech-soa": (kfin_video, 23), "gmail-forwarding": (gmail_video, 15)}
# Seconds of finished video per video; the timeline is written slower and played back to fit.
# CAMS matches the app's "Look 2" video; Gmail uses the same speed-up (owner, 3 Dec 2026).
LENGTH = {"cams-soa": 53, "gmail-forwarding": 41}
STEPS = {"cams-soa": ["Request", "Fill the form", "Inbox", "Back to Unifolio"],
         "kfintech-soa": ["Request", "Fill the form", "Inbox", "Back to Unifolio"],
         "gmail-forwarding": ["Add address", "Confirm code", "Create filter", "Done"]}

PAGE = r"""<!doctype html><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@500;600;700;800&family=DM+Sans:wght@500;700&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{width:1280px;height:720px;overflow:hidden;font-family:Manrope,'Segoe UI',sans-serif;color:#111827;
 background:radial-gradient(circle at 8% 4%,#dff7e8 0,transparent 38%),radial-gradient(circle at 95% 96%,#e3eefc 0,transparent 40%),#f4f6f7}
.abs{position:absolute}
#win{position:absolute;left:80px;top:40px;width:1120px;height:600px;background:#fff;border-radius:14px;box-shadow:0 24px 60px rgba(15,23,42,.18);overflow:hidden}
#tabs{height:40px;background:#e9ecef;display:flex;align-items:flex-end;padding:0 14px;gap:6px}
.dots{display:flex;gap:7px;align-self:center;margin-right:14px}.dots i{width:12px;height:12px;border-radius:6px}
.tab{height:31px;padding:0 16px;border-radius:9px 9px 0 0;font-size:12.5px;display:flex;align-items:center;gap:8px;color:#6b7280;min-width:170px}
.tab.on{background:#fff;color:#111827;font-weight:700}
#addr{height:34px;border-bottom:1px solid #e5e7eb;display:flex;align-items:center;gap:14px;padding:0 16px;color:#9ca3af;font-size:13px}
#addr span{background:#f3f4f6;border-radius:8px;padding:4px 14px;color:#4b5563;width:720px;white-space:nowrap;overflow:hidden}
#view{position:relative;width:1120px;height:526px;overflow:hidden;background:#fafbfb}
#shot{position:absolute;left:0;top:0;width:1440px;height:1200px;transform-origin:0 0}
#pill{position:absolute;right:20px;top:14px;background:#fff;border-radius:30px;box-shadow:0 6px 20px rgba(15,23,42,.16);padding:8px 16px;display:flex;align-items:center;gap:12px;font-size:12.5px;color:#6b7280;z-index:8}
#pill b{color:#111827}.seg{display:flex;gap:5px}.seg i{width:24px;height:4px;border-radius:2px;background:#e5e7eb;overflow:hidden}.seg em{display:block;height:100%;background:#16a34a}
#cap{position:absolute;left:50%;bottom:18px;transform:translateX(-50%);background:#fff;border:1px solid #e5e7eb;border-radius:12px;box-shadow:0 8px 24px rgba(15,23,42,.12);padding:12px 22px;font-size:15.5px;font-weight:600;white-space:nowrap;z-index:8}
#call{position:absolute;background:#fff;border-radius:12px;box-shadow:0 12px 32px rgba(15,23,42,.2);padding:12px 16px 12px 14px;display:flex;gap:12px;align-items:center;max-width:300px;z-index:7}
#call i{flex:none;width:28px;height:28px;border-radius:14px;background:#16a34a;color:#fff;display:flex;align-items:center;justify-content:center;font-style:normal;font-weight:800}
#call small{display:block;font-size:10px;letter-spacing:.08em;color:#6b7280;font-weight:800}#call span{font-size:14px;font-weight:700;line-height:1.35}
#cur{position:absolute;z-index:9;width:22px;height:30px;filter:drop-shadow(0 2px 3px rgba(0,0,0,.35))}
#ring{position:absolute;z-index:6;border-radius:50%;border:3px solid #16a34a}
.card{position:absolute;background:#fff;border-radius:16px;box-shadow:0 14px 40px rgba(15,23,42,.12);border:1px solid #eef0f2}
.eyebrow{color:#16a34a;font-size:11px;font-weight:800;letter-spacing:.08em}
h1,h2,h3{font-family:'DM Sans',Manrope,sans-serif;letter-spacing:-.01em}
.muted{color:#6b7280;font-size:13.5px;line-height:1.6}
.btn{background:#22c55e;color:#fff;font-weight:800;font-size:15px;border-radius:10px;text-align:center;padding:13px 0;position:absolute}
.field{position:absolute;border:1.5px solid #d1d5db;border-radius:9px;padding:11px 14px;font-size:14px;background:#fff;white-space:nowrap;overflow:hidden}
.nav{height:54px;border-bottom:1px solid #eef0f2;display:flex;align-items:center;padding:0 28px;gap:28px;font-size:13px;color:#6b7280;background:#fff}
.logo{display:flex;align-items:center;gap:8px;font-family:'DM Sans',sans-serif;font-weight:700;color:#111827;font-size:19px}
.chip{display:inline-flex;gap:8px;align-items:center;background:#fff;border-radius:12px;padding:11px 18px;font-size:14px;font-weight:700;box-shadow:0 8px 22px rgba(15,23,42,.1)}
.chip i{width:22px;height:22px;border-radius:11px;background:#dcfce7;color:#15803d;font-style:normal;display:flex;align-items:center;justify-content:center;font-size:12px}
.gm{position:absolute;inset:0;background:#fff;font-family:Arial,sans-serif}
.gmtop{height:54px;display:flex;align-items:center;gap:20px;padding:0 22px;border-bottom:1px solid #eee;font-size:19px;color:#5f6368}
.gmbtn{position:absolute;background:#1a73e8;color:#fff;border-radius:18px;padding:9px 22px;font-size:14px;font-weight:700}
</style>
<body><div id="stage"></div></body>
<script>
const RING=s=>`<svg width="${s}" height="${s}" viewBox="0 0 40 40" fill="none" stroke-width="6"><circle cx="20" cy="20" r="15" stroke="#111827"/><path d="M20 5a15 15 0 0 1 14 9.6" stroke="#22c55e"/></svg>`;
const LOGO=(s,f)=>`<div class="logo" style="font-size:${f}px">${RING(s)}Unifolio</div>`;
const ease=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2, clamp=x=>Math.max(0,Math.min(1,x)), mix=(a,b,p)=>a+(b-a)*p;
const imgs={};
function camera(key){ const b=key.at?[key.at[0],key.at[1],0,0]:key.box, z=key.zoom;
  const cx=key.at?(key.img.endsWith('open')?720:key.at[0]):b[0]+b[2]/2, cy=key.at?(key.img.endsWith('open')?590:key.at[1]):b[1]+b[3]/2;
  let x=1120/2-cx*z, y=526/2-cy*z;
  x=1440*z<1120?(1120-1440*z)/2:Math.min(0,Math.max(1120-1440*z,x)); y=Math.min(0,Math.max(526-1200*z,y));
  return {x,y,z}; }
function point(key){ if(key.scene!=='shot') return key.cur||null; const c=camera(key), b=key.at?[key.at[0],key.at[1],0,0]:key.box;
  const px=key.at?b[0]:b[0]+Math.min(b[2]*.55,150), py=key.at?b[1]:b[1]+b[3]*.7; return [80+c.x+px*c.z, 114+c.y+py*c.z]; }
function chrome(tabs,on,url,inner){ return `<div id="win"><div id="tabs"><div class="dots"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i></div>`+
  tabs.map((t,i)=>`<div class="tab${i===on?' on':''}">${i===0?RING(13):'<span style="width:12px;height:12px;border-radius:3px;background:#2563eb;display:inline-block"></span>'}${t}</div>`).join('')+
  `</div><div id="addr">‹ &nbsp; › &nbsp; ↻<span>🔒 ${url}</span></div><div id="view">${inner}</div></div>`; }
const nav=`<div class="nav">${LOGO(20,18)}<span>Overview</span><span>Holdings</span><span style="color:#111827;font-weight:700;border-bottom:2px solid #22c55e;padding:17px 0">Vault</span></div>`;
const R={
 title:(k,t)=>`<div class="abs" style="left:0;right:0;top:170px;text-align:center"><div style="display:flex;justify-content:center">${LOGO(42,38)}</div>
   <h1 style="font-size:34px;margin:28px 0 30px">${k.heading}</h1><div style="display:flex;gap:14px;justify-content:center">`+
   k.chips.map((c,i)=>`<div class="chip" style="opacity:${clamp((t-.5-i*.45)*3)};transform:translateY(${(1-clamp((t-.5-i*.45)*3))*10}px)"><i>${i+1}</i>${c}</div>`).join('')+`</div></div>`,
 request:k=>chrome(['Unifolio'],0,'unifolio.in/portfolio/mutual-funds/vault', nav+`<div class="card" style="left:340px;top:78px;width:440px;height:340px"></div>
   <div class="abs" style="left:370px;top:100px;width:380px"><div class="eyebrow">GET A STATEMENT</div><h2 style="margin:10px 0 10px;font-size:22px">Request your statement from ${k.name}</h2>
   <div class="muted">${k.name} emails a password-protected Statement of Account for the folio you choose.</div>
   <div class="card" style="position:relative;margin-top:20px;padding:12px 14px;box-shadow:none"><b style="font-size:14px">Alpha Flexi Cap ····5678</b><span style="float:right;color:#dc2626;font-size:12px;font-weight:800">Missing</span></div></div>
   <div class="btn" style="left:370px;top:290px;width:380px">Request Statement on ${k.name} ↗</div><div class="abs muted" style="left:370px;width:380px;text-align:center;top:350px;font-size:12px">Opens ${k.domain} in a new tab</div>`),
 inbox:k=>chrome(['Unifolio',k.sender+' Online','Inbox'],2,'mail.example.com/inbox',
   `<div class="abs" style="left:0;top:0;width:400px;height:526px;border-right:1px solid #eef0f2;background:#fff"><h3 style="padding:18px 24px">Inbox</h3>
    <div style="background:#ecfdf3;border-left:3px solid #22c55e;padding:14px 22px;display:flex;gap:12px"><div style="width:32px;height:32px;border-radius:16px;background:#1d4ed8;color:#fff;text-align:center;line-height:32px;font-weight:800">${k.sender[0]}</div><div style="font-size:13px"><b>${k.sender}</b><div>Your Account Statement</div></div></div>`+
    [0,1,2,3].map(()=>`<div style="display:flex;gap:12px;padding:16px 22px;border-bottom:1px solid #f3f4f6"><div style="width:30px;height:30px;border-radius:15px;background:#eef0f2"></div><div><div style="width:150px;height:9px;background:#eef0f2;border-radius:5px;margin:3px 0 9px"></div><div style="width:230px;height:9px;background:#f3f4f6;border-radius:5px"></div></div></div>`).join('')+`</div>`+
    (k.open?`<div class="abs" style="left:432px;top:22px;width:640px"><h2 style="font-size:21px">Your Account Statement</h2><div style="margin:16px 0;font-size:13px"><b>${k.sender}</b><div class="muted">to name@example.com</div></div>
    <div class="muted">The statement you requested is attached. The PDF opens with the password<br>you set on the ${k.sender} form.</div></div>
    <div class="card" style="left:432px;top:235px;width:360px;height:66px"></div><div class="abs" style="left:450px;top:250px;display:flex;gap:12px;align-items:center"><div style="width:30px;height:36px;border-radius:6px;background:#fee2e2;color:#dc2626;font-size:9px;font-weight:800;text-align:center;line-height:36px">PDF</div><div style="font-size:13px"><b>statement.pdf</b><div class="muted" style="font-size:11px">PDF · 84 KB</div></div></div>
    <div class="abs" style="left:762px;top:250px;width:34px;height:34px;border-radius:17px;background:#f3f4f6;text-align:center;line-height:34px;font-weight:800">↓</div>`:'')),
 upload:k=>chrome(['Unifolio','Inbox'],0,'unifolio.in/portfolio/mutual-funds/vault', nav+`<div class="card" style="left:320px;top:68px;width:480px;height:390px"></div>
   <div class="abs" style="left:350px;top:86px"><div class="eyebrow">VAULT</div><h2 style="font-size:21px;margin-top:6px">Upload a document</h2></div>
   <div class="field" style="left:350px;top:150px;width:420px;height:62px;border-style:dashed;border-color:#22c55e;background:#f0fdf4"><b>statement.pdf</b><div class="muted" style="font-size:11px">84 KB</div></div>
   <div class="abs" style="left:350px;top:230px;font-size:12px;font-weight:700">File password</div><div class="field" style="left:350px;top:250px;width:420px">${k.filled?'••••••••••••':'<span style="color:#9ca3af">Enter the password</span>'}</div>
   <div class="abs muted" style="left:350px;top:310px;font-size:12.5px">${k.filled>1?'☑':'☐'} Remember this password for statements like this</div>
   <div class="btn" style="left:350px;top:350px;width:420px">Upload</div>`),
 done:k=>chrome(['Unifolio','Inbox'],0,'unifolio.in/portfolio/mutual-funds/vault', nav+`<div class="abs" style="left:230px;top:96px;width:660px"><div style="display:flex;gap:12px;align-items:center"><div style="width:30px;height:30px;border-radius:15px;background:#22c55e;color:#fff;text-align:center;line-height:30px;font-weight:800">✓</div><h2>${k.gmail?'Forwarding is on':'Filed in your Vault'}</h2></div>
   <div class="card" style="position:relative;margin-top:22px;padding:6px 20px">`+
   (k.gmail?[['Your vault address','statements+r7k2q9@in.unifolio.example'],['Accepts mail from','CAMS, KFintech, NSDL, CDSL, fund houses']]:[['Alpha Flexi Cap ····5678','Statement of Account'],['How it came','Uploaded today']]).map(r=>`<div style="display:flex;justify-content:space-between;padding:15px 0;border-bottom:1px solid #f3f4f6;font-size:14px"><b>${r[0]}</b><span class="muted">${r[1]}</span></div>`).join('')+`</div></div>`),
 code:k=>chrome(['Unifolio','Gmail'],0,'unifolio.in/portfolio/mutual-funds/vault', nav+`<div class="card" style="left:320px;top:86px;width:480px;height:330px"></div>
   <div class="abs" style="left:354px;top:112px;width:412px"><h2 style="font-size:20px">Confirm in Gmail</h2><div class="muted" style="margin-top:34px;font-size:11px;font-weight:800;letter-spacing:.08em">GMAIL'S CONFIRMATION CODE</div><div style="font-size:40px;font-weight:800;letter-spacing:.14em;margin-top:8px">482913</div></div>
   <div class="btn" style="left:354px;top:292px;width:412px">Copy code</div>`),
 gm_settings:k=>chrome(['Unifolio','Gmail'],1,'mail.google.com/mail/u/0/#settings/fwdandpop (illustration)', `<div class="gm"><div class="gmtop">☰ <span style="color:#d93025;font-weight:700">M</span> Gmail</div>
   <div class="abs" style="left:40px;top:74px;font-size:19px">Settings</div><div class="abs" style="left:40px;top:116px;display:flex;gap:30px;font-size:13px;color:#5f6368"><span>General</span><span>Labels</span><span>Inbox</span><span style="color:#d93025;border-bottom:3px solid #d93025;padding-bottom:8px;font-weight:700">Forwarding and POP/IMAP</span><span>Filters</span></div>
   <div class="abs" style="left:40px;top:196px;font-size:14px;font-weight:700">Forwarding:</div><div class="field" style="left:250px;top:196px;width:230px;border-radius:5px">Add a forwarding address</div></div>`+
   (k.modal?`<div class="abs" style="inset:0;background:rgba(0,0,0,.35)"></div><div class="card" style="left:290px;top:140px;width:540px;height:220px;border-radius:10px"></div>
   <div class="abs" style="left:320px;top:164px;font:700 16px Arial">Add a forwarding address</div><div class="abs" style="left:320px;top:200px;font:13px Arial">Please enter a new forwarding email address:</div>
   <div class="field" style="left:320px;top:226px;width:480px;border-radius:5px;border-color:#1a73e8">statements+r7k2q9@in.unifolio.example</div><div class="gmbtn" style="left:622px;top:306px">Next</div>`:'')),
 gm_verify:k=>chrome(['Unifolio','Gmail'],1,'mail.google.com/mail/u/0/#settings/fwdandpop (illustration)', `<div class="gm"><div class="gmtop">☰ <span style="color:#d93025;font-weight:700">M</span> Gmail</div>
   <div class="abs" style="left:40px;top:84px;font-size:19px">Forwarding and POP/IMAP</div><div class="abs" style="left:40px;top:150px;font-size:14px;line-height:1.7">Verify statements+r7k2q9@in.unifolio.example<br><span style="color:#5f6368;font-size:13px">Enter the confirmation code.</span></div>
   <div class="field" style="left:250px;top:212px;width:340px;border-radius:5px">${k.filled?'482913':'<span style="color:#9ca3af">Confirmation code</span>'}</div><div class="gmbtn" style="left:662px;top:216px">Verify</div>
   <div class="abs" style="left:250px;top:326px;font-size:14px;line-height:2.4"><b>◉ Disable forwarding</b><br>○ Forward a copy of incoming mail to …</div></div>`),
 gm_search:k=>chrome(['Unifolio','Gmail'],1,'mail.google.com/mail/u/0/#search (illustration)', `<div class="gm"><div class="gmtop">☰ <span style="color:#d93025;font-weight:700">M</span> Gmail</div>
   <div class="field" style="left:120px;top:60px;width:830px;border-radius:22px;background:#f1f3f4;border:0;font-size:13.5px">🔍 &nbsp; from:(camsonline.com OR kfintech.com OR nsdl.co.in OR cdslindia.com) has:attachment</div>`+
   (k.panel===0?`<div class="gmbtn" style="left:765px;top:60px;background:#fff;color:#1a73e8;border:1px solid #dadce0">Create filter</div>`:
   `<div class="card" style="left:170px;top:130px;width:700px;height:270px;border-radius:10px"></div><div class="abs" style="left:196px;top:152px;font:13px Arial;color:#5f6368">When a message matches your search:</div>
    <div class="abs" style="left:196px;top:212px;font:15px Arial">${k.panel>0?'☑':'☐'} &nbsp;<b>Forward it to:</b></div><div class="field" style="left:350px;top:200px;width:440px;border-radius:5px">statements+r7k2q9@in.unifolio.example ▾</div>
    <div class="gmbtn" style="left:660px;top:336px">Create filter</div>`)+`</div>`),
};
function draw(keys,steps,duration,t){
  let i=0; while(i+1<keys.length&&keys[i+1].t<=t)i++;
  const key=keys[i], prev=keys[Math.max(0,i-1)], next=keys[i+1], dt=t-key.t, move=ease(clamp(dt/.9));
  let h='';
  if(key.scene==='shot'){
    const a=prev.scene==='shot'?camera(prev):{...camera(key),z:camera(key).z*.96}, b=camera(key);
    h=chrome(['Unifolio',key.img.startsWith('cams')?'CAMS Online':'KFintech'],1,key.url,
      `<img id="shot" src="${key.img}.jpg" style="transform:translate(${mix(a.x,b.x,move)}px,${mix(a.y,b.y,move)}px) scale(${mix(a.z,b.z,move)})">`);
  } else h=R[key.scene](key,dt);
  const target=point(key), from=point(prev)||[640,620];
  if(key.step){ const first=keys.find(x=>x.step===key.step).t, after=keys.find(x=>x.step>key.step), end=after?after.t:duration;
    h+=`<div id="pill"><div class="seg">`+[1,2,3,4].map(n=>`<i><em style="width:${n<key.step?100:n===key.step?clamp((t-first)/(end-first))*100:0}%"></em></i>`).join('')+`</div>Step ${key.step} of 4 <b>${steps[key.step-1]}</b></div>`; }
  h+=`<div id="cap" style="opacity:${prev.caption===key.caption?1:clamp(dt*4)}">${key.caption}</div>`;
  if(key.call){ const c=key.call, same=prev.call&&prev.call[1]===c[1]&&i>0;
    h+=`<div id="call" style="left:${c[2]}px;top:${c[3]}px;opacity:${same?1:clamp((dt-.35)*3)};transform:translateY(${same?0:(1-clamp((dt-.35)*3))*8}px)"><i>✓</i><div><small>${c[0]}</small><span>${c[1]}</span></div></div>`; }
  if(target){ const x=mix(from[0],target[0],move), y=mix(from[1],target[1],move);
    if(key.click&&dt>.9&&dt<1.45){const p=(dt-.9)/.55, s=14+p*34; h+=`<div id="ring" style="left:${target[0]-s/2}px;top:${target[1]-s/2}px;width:${s}px;height:${s}px;opacity:${1-p}"></div>`;}
    h+=`<svg id="cur" viewBox="0 0 22 30" style="left:${x}px;top:${y}px"><path d="M1 1v22l6-5 4 10 4-2-4-9h8z" fill="#111" stroke="#fff" stroke-width="1.6"/></svg>`; }
  const stage=document.getElementById('stage');
  stage.innerHTML=h;
  const img=stage.querySelector('#shot'); return img?img.decode().catch(()=>{}):null;
}
</script>"""


def boxes(capture: Path, keys):
    found = {}
    for form in ("cams", "kfin"):
        for state in json.loads((capture / f"{form}.json").read_text())["states"]:
            found[f"{form}_{state['name']}"] = state["box"]
    for key in keys:
        if key["scene"] == "shot":
            key["box"] = found[key["img"]]
            if key["box"] is None and "at" not in key:
                raise SystemExit(f"no box captured for {key['img']}")
    return keys


def main(capture: Path, out: Path, names, stills=False):
    out.mkdir(parents=True, exist_ok=True)
    html = capture / "compose.html"
    html.write_text(PAGE, encoding="utf-8")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.goto(html.resolve().as_uri(), wait_until="networkidle")
        page.evaluate("document.fonts.ready")
        for name in names:
            make, poster_at = VIDEOS[name]
            duration, keys = make()
            keys = boxes(capture, keys)
            length = LENGTH.get(name, duration)
            speed = duration / length
            page.evaluate("([k,s,d])=>{window.A=[k,s,d]}", [keys, STEPS[name], duration])

            def frame(t):
                page.evaluate("t=>draw(...A,t)", t)
                return page.screenshot(type="jpeg", quality=92)

            if stills:
                for index, key in enumerate(keys):
                    nxt = keys[index + 1]["t"] if index + 1 < len(keys) else duration
                    (out / f"{name}-{index:02d}.jpg").write_bytes(frame(min(key["t"] + 1.2, nxt - 0.05)))
                print(name, len(keys), "stills")
                continue
            encoder = subprocess.Popen([ffmpeg, "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
                                        "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                                        str(out / f"{name}.mp4")], stdin=subprocess.PIPE)
            for number in range(length * FPS):
                encoder.stdin.write(frame(number / FPS * speed))
            encoder.stdin.close()
            if encoder.wait():
                raise SystemExit(f"encoding failed for {name}")
            (out / f"{name}.jpg").write_bytes(frame(poster_at))
            chapters = [next(x for x in keys if x["step"] == n) for n in (1, 2, 3, 4)]
            lines = [f"{name} (about {length} seconds, no sound)", ""]
            for n, chapter in enumerate(chapters, 1):
                said = list(dict.fromkeys(x["caption"] for x in keys if x["step"] == n))
                lines += [f"{n}. {STEPS[name][n - 1]}  [{round(chapter['t'] / speed, 1)} s]", " ".join(said), ""]
            (out / f"{name}.txt").write_text("\n".join(lines), encoding="utf-8")
            print(name, length, "s; chapters", [round(c["t"] / speed, 1) for c in chapters])
        browser.close()


if __name__ == "__main__":
    args = sys.argv[1:]
    stills = "--stills" in args
    args = [a for a in args if a != "--stills"]
    main(Path(args[0]), Path(args[1]), args[2:] or list(VIDEOS), stills)
