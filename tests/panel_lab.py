"""What test_16_panel.py and test_16_panel_facts.py share: the page of the Deck's quick menu (deckpanel.INDEX_JS) in a real browser engine (Edge or Chrome, without a window, no network),
with a small stand-in for React and for Steam's parts. Only a folder of the test is written."""
import base64, html, json, os, shutil, subprocess
from pathlib import Path
LAB = r'''
const later = window.setTimeout.bind(window), timers = [], calls = [], toasts = [], heardBy = {}, results = [], state = { busy: "", answers: {}, reply: { ok: true }, broken: null };
window.setTimeout = (f, ms) => { timers.push({ f, ms }); return timers.length; }; window.clearTimeout = (n) => { if (timers[n - 1]) timers[n - 1].off = true; };
const settle = async () => { for (let i = 0; i < 6; i++) await new Promise((r) => later(r, 0)); };
// A small stand-in for React: elements, function parts with useState / useRef / useEffect, and React's own refusal of an object as a child
const Fragment = Symbol("fragment"), flat = (c) => (Array.isArray(c) ? c.flatMap(flat) : [c]);
const h = (type, props, ...children) => { if (!type) throw new Error("an element without a type"); const p = { ...(props || {}) }; if (children.length) p.children = children.length === 1 ? children[0] : children; return { el: true, type, props: p, key: p.key }; };
const hooks = new Map(); let now = null, used = null, root = null, host = null, dirty = false;
const slot = (make) => { const list = now.list, i = now.i++; if (i >= list.length) list.push(make()); return list[i]; };
const again = () => { if (dirty) return; dirty = true; Promise.resolve().then(() => { dirty = false; draw(); }); };
const React = { createElement: h, Fragment,
  useState: (first) => { const s = slot(() => ({ v: typeof first === "function" ? first() : first })); return [s.v, (n) => { const v = typeof n === "function" ? n(s.v) : n; if (!Object.is(v, s.v)) { s.v = v; again(); } }]; },
  useRef: (v) => slot(() => ({ current: v })),
  useEffect: (f, deps) => { const s = slot(() => ({})); if (!s.deps || !deps || deps.some((x, i) => !Object.is(x, s.deps[i]))) { s.deps = deps; s.todo = f; } } };
const UNITLESS = new Set(["opacity", "fontWeight", "flex"]);
const build = (node, path, into) => {
  if (node === null || node === undefined || typeof node === "boolean") return;
  if (typeof node === "string" || typeof node === "number") { into.append(String(node)); return; }
  if (Array.isArray(node)) { const keys = node.filter((n) => n && n.el && n.key !== undefined).map((n) => n.key); if (new Set(keys).size !== keys.length) throw new Error("two children with the same key"); node.forEach((n, i) => build(n, path + "/" + (n && n.key !== undefined ? n.key : i), into)); return; }
  if (!node.el) throw new Error("Objects are not valid as a React child: " + JSON.stringify(node));
  if (node.type === Fragment) return build(node.props.children, path + "/f", into);
  if (typeof node.type === "function") { const at = path + "/" + node.type.name, was = now; if (!hooks.has(at)) hooks.set(at, []); used.add(at); now = { list: hooks.get(at), i: 0 }; const got = node.type(node.props); now = was; return build(got, at, into); }
  const e = node.type === "svg" || node.type === "path" ? document.createElementNS("http://www.w3.org/2000/svg", node.type) : document.createElement(node.type);
  for (const [k, v] of Object.entries(node.props)) { if (k === "style") { for (const [a, b] of Object.entries(v || {})) if (b !== undefined) e.style[a] = typeof b === "number" && !UNITLESS.has(a) ? b + "px" : b; } else if (k === "onClick" && v) e.onclick = v; else if (k.startsWith("data-")) e.setAttribute(k, v); else if (k === "className") e.className = v; }
  build(node.props.children, path + "/" + node.type, e); into.append(e);
};
const draw = () => {
  const fresh = document.createElement("div"); used = new Set(); build(root, "", fresh); host.replaceChildren(...fresh.childNodes);
  for (const [at, list] of hooks) { if (!used.has(at)) { list.forEach((s) => s.end && s.end()); hooks.delete(at); } else list.forEach((s) => { if (s.todo) { const f = s.todo; s.todo = null; if (s.end) s.end(); s.end = f() || undefined; } }); }
};
const mount = (el) => { root = el; draw(); }, unmount = () => mount(null);
// Stand-ins for Steam's parts, with about their look. Each notes what it was given, so a test can press it
const parts = []; const saw = (kind, p, el) => { parts.push({ kind, p }); return el; };
const DFL = {
  PanelSection: (p) => h("div", { className: "section" }, p.title ? h("div", { className: "heading" }, p.title) : null, p.children),
  PanelSectionRow: (p) => h("div", { className: "line" }, p.children),
  ButtonItem: (p) => saw("button", p, h("div", null, h("div", { className: "button" + (p.disabled ? " off" : "") }, p.children), p.description ? h("div", { className: "small" }, p.description) : null)),
  Field: (p) => saw("field", p, h("div", { className: "field" + (p.bottomSeparator === "none" ? "" : " under") }, h("div", null, p.label), p.description ? h("div", { className: "small" }, p.description) : null)),
  ToggleField: (p) => saw("toggle", p, h("div", { className: "toggle" }, h("div", null, p.label, p.description ? h("div", { className: "small" }, p.description) : null), h("span", { className: "knob" + (p.checked ? " on" : "") }, h("i", null)))),
  DropdownItem: (p) => saw("choice", p, h("div", { className: "field" }, h("div", null, p.label), p.description ? h("div", { className: "small" }, p.description) : null, h("div", { className: "button drop" }, (p.rgOptions.find((o) => o.data === p.selectedOption) || { label: "?" }).label, h("span", null, "\u25be")))),
  Focusable: (p) => saw("focus", p, h("div", { style: p.style }, p.children)),
};
window.SP_REACT = React; window.DFL = DFL;
window.__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit = { connect: (version, name) => ({
  callable: (first) => async (...a) => { let what = first; if (what === "code") { state.asked = (state.asked || 0) + 1; return state.code ? state.code(a[0]) : { stamp: "", page: "" }; } if (what === "call") what = a.shift();      // 16.3: the small part passes everything on
  calls.push([what, ...a]); if (state.broken) throw state.broken; if (what === "progress") { calls.pop(); return state.far || {}; } if (what === "look") { const v = state.answers[a[0]]; return v && typeof v === "object" ? { ...v, busy: state.busy } : v; } return state.reply; },
  addEventListener: (e, f) => { heardBy[e] = f; return f; }, removeEventListener: (e, f) => { if (heardBy[e] === f) delete heardBy[e]; }, toaster: { toast: (t) => toasts.push(t) } }) };
const redraw = () => { parts.length = 0; draw(); };
const shown = () => host.innerText.replace(/\s+/g, " "), find = (kind, text) => { redraw(); const has = (n) => (typeof n === "string" ? n : Array.isArray(n) ? n.map(has).join(" ") : n && n.el ? has(n.props.children) : ""); return parts.find((q) => q.kind === kind && (has(q.p.label) + " " + has(q.p.children)).includes(text)); };
const click = async (kind, text) => { const q = find(kind, text); if (!q) throw new Error("not on the page: " + text); if (q.p.disabled) return false; const f = q.p.onClick || q.p.onActivate; if (f) { f({}); if (q.p.onActivate && q.p.onClick) q.p.onActivate({}); } await settle(); return !!f; };
const colourOf = (text) => { const all = [...host.querySelectorAll("*")].filter((e) => e.textContent === text); const e = all[all.length - 1]; return e ? getComputedStyle(e).color : "none"; };
const alive = () => timers.filter((t) => !t.off && !t.done && t.ms !== 1000),      // 1000: only the bar (16.2, test_16_2_progress.py)
  fire = async () => { const t = alive()[0]; t.done = true; t.f(); await settle(); };
'''
STYLE = """body{margin:0;background:#0e141b;color:#dcdedf;font:15px/1.4 'Segoe UI',sans-serif}#host{padding:0 16px 16px;box-sizing:border-box;width:WIDEpx}.decky{padding:12px 16px;font-size:16px;font-weight:600;color:#fff}
.heading{color:#9aa4ad;font-size:13px;margin:16px 0 4px}.small{color:#9aa4ad;font-size:13px}.field{padding:8px 0}.under{border-bottom:1px solid #222b34}.button{background:#23303d;color:#fff;border-radius:4px;padding:10px;margin:7px 0;text-align:center}.off{opacity:.5}
.drop{display:flex;justify-content:space-between}.toggle{display:flex;justify-content:space-between;align-items:center;padding:8px 0}.knob{flex:none;width:36px;height:20px;border-radius:10px;background:#3d4955;position:relative}.knob i{position:absolute;left:2px;top:2px;width:16px;height:16px;border-radius:50%;background:#fff}
.on{background:#1a9fff}.on i{left:auto;right:2px}#out{display:none}"""
def page_text(index_js, samples, scene, wide=420, decky=False):
    module = base64.b64encode(index_js.encode()).decode(); samples = json.dumps(samples).replace("<", "\\u003c")
    return (f"<!doctype html><meta charset=utf-8><style>{STYLE.replace('WIDE', str(wide))}</style>" + ("<div class=decky>&larr;&nbsp; Game Save Manager</div>" if decky else "") + "<div id=host></div><pre id=out></pre><script type=module>"
            + LAB + f'\nhost = document.getElementById("host"); const S = {samples}; const finish = () => {{ document.getElementById("out").textContent = JSON.stringify(results); }};\n'
            + f'try {{ const plugin = (await import("data:text/javascript;base64,{module}")).default();\n{scene}\n}} catch (e) {{ results.push(["the page can be loaded", false, String(e && e.stack || e)]); }}\nfinish();</script>')
def browser():
    named = [Path(os.environ.get(root, "C:/none")) / rest for root in ("ProgramFiles(x86)", "ProgramFiles") for rest in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe")] if os.name == "nt" else []
    return next((str(p) for p in named if p.is_file()), None) or next((found for found in map(shutil.which, ("microsoft-edge", "google-chrome", "chromium", "chromium-browser")) if found), None)
def engine(at, name, text, *more):
    at.mkdir(parents=True, exist_ok=True); page = at / f"{name}.html"; page.write_text(text, encoding="utf-8")
    words = [browser(), "--headless=new", f"--user-data-dir={at / 'profile'}", "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-sync", "--disable-component-update", "--disable-background-networking",
             "--disable-gpu", "--host-resolver-rules=MAP * ~NOTFOUND", "--virtual-time-budget=20000", *more, page.as_uri()]
    return subprocess.run(words, capture_output=True, timeout=100, stdin=subprocess.DEVNULL).stdout.decode("utf-8", "replace")
def answers(at):
    """Is there a browser, and does it answer without a window? "" = yes, else why not."""
    if not browser(): return "neither Edge nor Chrome is here"
    return "" if "it runs" in engine(at, "ready", "<!doctype html><p id=p></p><script type=module>document.getElementById('p').textContent = 'it' + ' runs'</script>", "--dump-dom") else "the browser here does not answer without a window"
def tests_in(at, name, text):
    """What the scenes found: [[name, good, detail]], and the end of the page when there is nothing."""
    dom = engine(at, name, text, "--dump-dom"); found = dom.partition('<pre id="out">')[2].partition("</pre>")[0]; return json.loads(html.unescape(found)) if found else [], dom[-400:]
def picture(folder, at, name, text, wide, tall):
    engine(at, name, text, f"--screenshot={folder / (name + '.png')}", f"--window-size={wide},{tall}", "--force-device-scale-factor=2", "--hide-scrollbars"); print("picture", name, (folder / f"{name}.png").is_file())
