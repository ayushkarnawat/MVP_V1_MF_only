"""Builds the three silent Vault tutorial videos (P2-b2 Task 9) from drawn scenes.

Run: python build.py <out-dir>   (needs playwright and imageio-ffmpeg)
All people, folios and addresses are invented. Form wording follows the public CAMS
and KFintech pages as read on 2 Dec 2026; Gmail screens are illustrations.
"""
import json, subprocess, sys
from pathlib import Path
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

FPS, W, H = 12, 1280, 720

def field(label, value="", kind="in"):
    return {"l": label, "v": value, "k": kind}

def scene(at, step, title, caption, url="", fields=(), rows=(), button="", note=""):
    return dict(at=at, step=step, title=title, caption=caption, url=url, fields=list(fields),
                rows=list(rows), button=button, note=note)

def registrar(name, url, fields, form_caption, sender):
    return [
        scene(0, 1, f"Unifolio → {name}", f"Press Request Statement on {name}. The official {name} website opens in a new tab.",
              url="unifolio.in", rows=["Alpha Flexi Cap ····2210  —  Missing"], button=f"Request Statement on {name} ↗"),
        scene(13, 2, f"{name} · Account Statement", form_caption, url=url, fields=fields[:len(fields)//2 + 1]),
        scene(25, 2, f"{name} · Account Statement", "Set a password and remember it. You will need it to open the file. Then press Submit.",
              url=url, fields=fields, button="Submit"),
        scene(37, 3, "Your inbox", f"{name} emails the statement as a password-protected PDF. Download it.",
              url="mail", rows=[f"{sender}  ·  Your account statement  ·  statement.pdf", "Opens with the password you chose"]),
        scene(52, 4, "Back to Unifolio", "With forwarding on, it reaches your vault by itself. Otherwise, upload it here and type the same password.",
              url="unifolio.in", rows=["statement.pdf  —  filed under Alpha Flexi Cap ····2210"], button="Upload"),
    ]

VIDEOS = {
    "cams-soa": (64, registrar("CAMS", "camsonline.com › Single Folio Account Statement", [
        field("MUTUAL FUND *", "Alpha Mutual Fund", "sel"), field("FOLIO NO", "2210"),
        field("EMAIL *", "your registered email"), field("PERIOD", "Since inception", "radio"),
        field("STATEMENT FORMAT *", "PDF", "radio"), field("PASSWORD *", "••••••••••"),
        field("CONFIRM PASSWORD *", "••••••••••")],
        "Choose the mutual fund. Enter your folio number and the email registered with it. Choose Since inception and PDF.", "CAMS")),
    "kfintech-soa": (62, registrar("KFintech", "mfs.kfintech.com › Account Statement by Email / Folio", [
        field("Based On", "Folio", "radio"), field("Type", "PDF", "radio"), field("Select Fund", "Zeta Mutual Fund", "sel"),
        field("Enter Folio Number", "4471"), field("Enter Password", "••••••••••"),
        field("Re-Enter Password", "••••••••••"), field("Security Check", "type the characters shown")],
        "Choose Folio, then PDF. Select the fund and enter your folio number.", "KFintech")),
    "gmail-forwarding": (50, [
        scene(0, 1, "Gmail · Forwarding and POP/IMAP", "In Gmail: Settings › See all settings › Forwarding and POP/IMAP › Add a forwarding address.",
              url="mail.google.com (illustration)", fields=[field("Add a forwarding address", "statements+r7k2q9@in.unifolio.example")], button="Next"),
        scene(12, 2, "Unifolio shows Gmail's code", "Copy the confirmation code from Unifolio, paste it in Gmail and press Verify.",
              url="unifolio.in", rows=["GMAIL'S CONFIRMATION CODE", "482913"], button="Copy code"),
        scene(20, 2, "Gmail · Verify", "Keep \"Disable forwarding\" selected. The filter in the next step forwards only statements.",
              url="mail.google.com (illustration)", fields=[field("Confirmation code", "482913"), field("Forwarding", "Disable forwarding", "radio")], button="Verify"),
        scene(28, 3, "Gmail · Search", "In Gmail's search box, paste the search text, then press Create filter.", url="mail.google.com (illustration)",
              fields=[field("Search mail", "from:(camsonline.com OR kfintech.com OR nsdl.co.in OR cdslindia.com) has:attachment")], button="Create filter"),
        scene(36, 3, "Gmail · New filter", "Tick Forward it to, choose your vault address, then press Create filter.", url="mail.google.com (illustration)",
              rows=["☑  Forward it to:  statements+r7k2q9@in.unifolio.example"], button="Create filter"),
        scene(44, 4, "Done", "New statements now reach your vault by themselves. Older ones already in your inbox are not forwarded; forward them by hand.",
              url="unifolio.in", rows=["Forwarding is on"]),
    ]),
}
CHAPTERS = {"registrar": ["1. Request", "2. Fill the form", "3. Inbox", "4. Back to Unifolio"],
            "gmail": ["Add address", "Confirm code", "Create filter", "Done"]}

PAGE = """<!doctype html><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0;font-family:Manrope,'DM Sans',Inter,'Segoe UI',sans-serif}
body{width:1280px;height:720px;background:#111;padding:34px;color:#111}
#win{width:100%;height:100%;background:#F5F6F8;border-radius:16px;position:relative;overflow:hidden}
#bar{height:46px;background:#fff;border-bottom:1px solid #E6E8EB;display:flex;align-items:center;padding:0 22px;gap:8px;color:#6b7280;font-size:16px}
.dot{width:11px;height:11px;border-radius:6px;background:#D8DBE0}
#body{padding:22px 40px}h1{font-size:26px;margin-bottom:18px}
#grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}.f.wide{grid-column:1/-1}
.f{background:#fff;border:1.5px solid #CDD2D9;border-radius:10px;padding:10px 16px;min-height:70px}
.f.on{border-color:#22C55E;box-shadow:0 0 0 3px rgba(34,197,94,.22)}
.l{font-size:13px;color:#6b7280;font-weight:700}.v{font-size:20px;margin-top:5px;white-space:nowrap}
.row{background:#fff;border:1.5px solid #CDD2D9;border-radius:10px;padding:18px 20px;font-size:21px;margin-bottom:12px}
#btn{display:inline-block;margin-top:18px;background:#22C55E;color:#fff;font-weight:700;font-size:19px;border-radius:10px;padding:12px 24px}
#cap{position:absolute;left:0;right:0;bottom:0;background:#fff;border-top:1px solid #E6E8EB;padding:16px 200px 16px 40px;font-size:21px;line-height:1.45;min-height:92px}
#step{position:absolute;right:30px;bottom:30px;background:#22C55E;color:#111;font-weight:800;border-radius:30px;padding:9px 18px;font-size:16px}
</style><div id="win"><div id="bar"><i class="dot"></i><i class="dot"></i><i class="dot"></i><span id="url"></span></div><div id="body"></div><div id="cap"></div><div id="step"></div></div>
<script>
const esc=s=>s.replace(/&/g,'&amp;').replace(/</g,'&lt;');
function draw(s,t){ // t = seconds into the scene; values type themselves in, one field after another
 url.textContent=s.url; cap.textContent=s.caption; step.textContent='Step '+s.step+' of 4';
 let h='<h1>'+esc(s.title)+'</h1><div id="grid">';
 s.fields.forEach((f,i)=>{const start=0.8+i*1.1, n=Math.max(0,Math.floor((t-start)*28));
  h+='<div class="f'+(f.v.length>34?' wide':'')+(t>=start&&t<start+1.1?' on':'')+'"><div class="l">'+esc(f.l)+'</div><div class="v">'+(f.k==='radio'?(n>0?'◉ ':'○ '):'')+esc(f.k==='in'?f.v.slice(0,n):(n>0?f.v:''))+(f.k==='sel'?' ▾':'')+'</div></div>'});
 h+='</div>'; s.rows.forEach((r,i)=>{h+='<div class="row" style="opacity:'+Math.min(1,Math.max(0,(t-0.4-i*0.8)*2))+'">'+esc(r)+'</div>'});
 if(s.button){const p=t>2.5+s.fields.length*1.1; h+='<div id="btn" style="'+(p?'box-shadow:0 0 0 6px rgba(34,197,94,.3)':'')+'">'+esc(s.button)+'</div>'}
 body_.innerHTML=h;}
const body_=document.getElementById('body');
</script>"""

def build(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with sync_playwright() as p:
        browser = p.chromium.launch(); page = browser.new_page(viewport={"width": W, "height": H})
        page.set_content(PAGE)
        for name, (duration, scenes) in VIDEOS.items():
            enc = subprocess.Popen([ffmpeg, "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
                                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "24", "-movflags", "+faststart",
                                    str(out / f"{name}.mp4")], stdin=subprocess.PIPE)
            last_key = shot = None
            for frame in range(duration * FPS):
                t = frame / FPS
                s = [x for x in scenes if x["at"] <= t][-1]
                page.evaluate("([s,t])=>draw(s,t)", [s, t - s["at"]])
                key = page.inner_html("#win")
                if key != last_key:  # screenshot only when the picture changed
                    shot, last_key = page.screenshot(type="png"), key
                enc.stdin.write(shot)
                if frame == 11 * FPS if name == "gmail-forwarding" else frame == 21 * FPS:
                    (out / f"{name}.jpg").write_bytes(page.screenshot(type="jpeg", quality=85))
            enc.stdin.close()
            if enc.wait():
                raise SystemExit(f"encoding failed for {name}")
            labels = CHAPTERS["gmail" if name == "gmail-forwarding" else "registrar"]
            firsts = [next(s for s in scenes if s["step"] == i + 1) for i in range(4)]
            (out / f"{name}.txt").write_text(f"{name} (about {duration} seconds, no sound)\n\n" + "".join(
                f"{labels[i]}  [{firsts[i]['at']} s]\n" + " ".join(s["caption"] for s in scenes if s["step"] == i + 1) + "\n\n"
                for i in range(4)), encoding="utf-8")
            print(name, duration, "s", [f["at"] for f in firsts])
        browser.close()

if __name__ == "__main__":
    build(Path(sys.argv[1]))
