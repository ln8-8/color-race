// The next Instagram post of the plan, on the flag ball of its country.
const FULL = { maxWidth: "infinity", maxHeight: "infinity" };
const LEFT = { maxWidth: "infinity", frameAlign: "leading" };
const DAY = 86400000;
const dayAt = (year, month, day) => Date.UTC(year, month - 1, day) / DAY;
const FORMATS = new Map(), formatOf = (locale, options) => { const key = locale + JSON.stringify(options); if (!FORMATS.has(key)) FORMATS.set(key, new Intl.DateTimeFormat(locale, options)); return FORMATS.get(key); };
const dayOf = (when, zone) => {
  if (typeof when === "string" && /^\d{4}-\d{2}-\d{2}([T ][\d:.]+)?$/.test(when)) return dayAt(+when.slice(0, 4), +when.slice(5, 7), +when.slice(8, 10));
  if (typeof when === "number" && Math.abs(when) < 1e7) return when;
  const date = new Date(typeof when === "number" && when >= 1e9 && when < 4e9 ? when * 1000 : when ?? NaN), p = {};
  if (isNaN(date)) return NaN;
  for (const { type, value } of formatOf("en-US", { timeZone: zone, year: "numeric", month: "numeric", day: "numeric" }).formatToParts(date)) p[type] = +value;
  return dayAt(p.year, p.month, p.day);
};
const sayDay = (day, locale, options = { weekday: "short", month: "short", day: "numeric" }) => formatOf(locale, { ...options, timeZone: "UTC" }).format(new Date(day * DAY));

// THE PLAN: 15 days from Dec 22, each at 20:00 in Yerevan (16:00 UTC). Name, short name, ball.
const FIRST = dayAt(2026, 12, 22), CAPTIONS = "https://claude.ai/artifact/VKmTp4VDPJK9aZjQDJ8DM5";
const POSTS = [
  ["Mummy King final", "Mummy King", "pt"],
  ["Secret Santa", "Secret Santa", "it"],
  ["Secret Santa 2", "Secret Santa 2", "sk"],
  ["Pause the light", "Pause game", "gb"],
  ["Mystery boxes", "Mystery boxes", "am"],
  ["Secret Santa 3", "Secret Santa 3", "jp"],
  ["Stories only", "Stories only", ""],
  ["Pause the light 2", "Pause game 2", "ar"],
  ["Mystery boxes 2", "Boxes 2", "in"],
  ["New Year gifts", "New Year gifts", "us"],
  ["Stories only", "Stories only", ""],
  ["Pause the light 3", "Pause game 3", "gh"],
  ["Mystery boxes 3", "Boxes 3", "ma"],
  ["Stories only", "Stories only", ""],
  ["The favourite one", "Favourite one", "sk"],
].map(([name, short, flag], i) => ({ i: i === 1 ? 14 : i ? i - 1 : 0, name,   // i is the key in the state: Secret Santa came later
   short, flag, day: FIRST + i, at: (FIRST + i) * DAY + 16 * 3600000 }));
const N = POSTS.length;

const BLUE = { ground: { light: "#1F56E8", dark: "#10275F" }, ink: "#FFFFFF", gray: "#FFFFFFE0", accent: "#FFE04A" };
const DUE = { ground: { light: "#FFE04A", dark: "#4A3B00" }, ink: { light: "#0D1838", dark: "#FFFFFF" }, gray: { light: "#0D1838D0", dark: "#FFFFFFD0" }, accent: { light: "#0D1838", dark: "#FFE04A" } };

// A flag ball. D is its width.
const fill = (c, o) => Rectangle({ fill: c, ...o });
const rows = (D, ...c) => VStack({ spacing: 0, width: D, height: D }, c.map(x => fill(x, { width: D, height: D / c.length })));
const cols = (D, ...c) => HStack({ spacing: 0, width: D, height: D }, c.map(([x, part]) => fill(x, { width: D * part, height: D })));
const lines = (D, d, color, width) => Path({ d, width: D, height: D, stroke: color, lineWidth: D * width });
const CROSS = [["M", 0.5, 0], ["L", 0.5, 1], ["M", 0, 0.5], ["L", 1, 0.5]], SALTIRE = [["M", 0, 0], ["L", 1, 1], ["M", 1, 0], ["L", 0, 1]];
const STAR = [...Array(10)].map((_, i) => { const a = (i * 36 - 90) * Math.PI / 180, q = i % 2 ? 0.2 : 0.5; return [i ? "L" : "M", 0.5 + q * Math.cos(a), 0.5 + q * Math.sin(a)]; }).concat([["Z"]]);
const SHIELD = [["M", 0.05, 0], ["L", 0.95, 0], ["L", 0.95, 0.5], ["Q", 0.9, 0.85, 0.5, 1], ["Q", 0.1, 0.85, 0.05, 0.5], ["Z"]], TWO_BARS = [["M", 0.5, 0], ["L", 0.5, 1], ["M", 0.2, 0.28], ["L", 0.8, 0.28], ["M", 0.05, 0.56], ["L", 0.95, 0.56]];
const star = (d, o) => Path({ d: STAR, width: d, height: d, ...o });
const turn = D => (D < 50 ? 0 : -D * 0.19);   // the ball looks at the words
const FLAGS = {
  "": D => [fill("#FF6FB1", { width: D, height: D })],
  pt: D => [cols(D, ["#0B7A3B", 0.4], ["#E3262E", 0.6])],
  sk: D => [rows(D, "#FFFFFF", "#0B4EA2", "#EE1C25"), ...[["#FFFFFF", 0.4], ["#EE1C25", 0.32]].map(([color, q]) => Path({ d: SHIELD, width: D * q, height: D * q, fill: color, offset: { x: turn(D), y: D * (D < 50 ? 0 : 0.24) } })),
    Path({ d: TWO_BARS, width: D * 0.2, height: D * 0.22, stroke: "#FFFFFF", lineWidth: D * 0.04, offset: { x: turn(D), y: D * (D < 50 ? -0.01 : 0.23) } })],
  gb: D => [fill("#1B3E9C", { width: D, height: D }), lines(D, SALTIRE, "#FFFFFF", 0.14), lines(D, CROSS, "#FFFFFF", 0.28), lines(D, CROSS, "#D3172E", 0.15)],
  jp: D => [fill("#FFFFFF", { width: D, height: D }), Circle({ fill: "#D3172E", width: D * 0.56, height: D * 0.56, offset: { x: turn(D), y: 0 } })],
  am: D => [rows(D, "#D90012", "#0A37B0", "#F2A800")],
  it: D => [D < 50 ? cols(D, ["#0B8C45", 0.34], ["#FFFFFF", 0.33], ["#CE2B37", 0.33]) : cols(D, ["#0B8C45", 0.24], ["#FFFFFF", 0.22], ["#CE2B37", 0.54])],
  ar: D => [rows(D, "#74ACDF", "#FFFFFF", "#74ACDF")],
  in: D => [rows(D, "#FF9933", "#FFFFFF", "#138808")],
  gh: D => [rows(D, "#CE1126", "#FCD116", "#006B3F")],
  ma: D => [fill("#C1272D", { width: D, height: D }), star(D * 0.36, { fill: "#0E8A4A", offset: { x: turn(D), y: D * 0.26 } })],
  us: D => [rows(D, "#B22234", "#FFFFFF", "#B22234", "#FFFFFF", "#B22234", "#FFFFFF", "#B22234"), fill("#2B3A78", { width: D * 0.5, height: D * 0.43, offset: { x: -D * 0.25, y: -D * 0.285 } })],
};
const eye = d => ZStack({ width: d, height: d }, Circle({ fill: "#0D1838", width: d, height: d }), Circle({ fill: "#FFFFFF", width: d * 0.88, height: d * 0.88 }), Circle({ fill: "#0D1838", width: d * 0.5, height: d * 0.5, offset: { x: -d * 0.17, y: 0 } }));
const ball = (flag, D, due) => ZStack({ width: D, height: D, background: "#FFFFFF", clip: "circle" }, FLAGS[flag](D),
  D < 50 ? null : HStack({ spacing: D * 0.03, offset: { x: -D * 0.19, y: -D * 0.08 } }, eye(D * (due ? 0.28 : 0.26)), eye(D * (due ? 0.28 : 0.26))));

const doneOf = ctx => ctx.state.done || {};
const countOf = ctx => POSTS.filter(p => doneOf(ctx)[p.i]).length;
const nextOf = ctx => POSTS.find(p => !doneOf(ctx)[p.i]);
const hourOf = (ctx, at) => { const p = {}; for (const { type, value } of formatOf("en-US", { timeZone: ctx.timeZone, hour: "numeric", minute: "2-digit", hourCycle: "h23" }).formatToParts(new Date(at))) p[type] = value;
  return ctx.units?.hours === 12 ? (p.hour % 12 || 12) + (p.minute === "00" ? "" : ":" + p.minute) + (p.hour < 12 ? " AM" : " PM") : String(+p.hour).padStart(2, "0") + ":" + p.minute; };
const whenOf = (ctx, p) => { const n = dayOf(p.at, ctx.timeZone) - dayOf(ctx.now, ctx.timeZone); return n < 0 ? "Late" : n === 0 ? "Today" : n === 1 ? "Tomorrow" : sayDay(dayOf(p.at, ctx.timeZone), ctx.locale, { month: "short", day: "numeric" }); };

widget = {
  layout: 2,
  initialState: { done: { 0: true }, last: null },
  refreshMinutes: 720,
  leftOut: { small: ["mark"], medium: ["mark"] },
  timeline(ctx) {
    const out = [];
    for (let i = 1; i <= 3; i++) { const d = new Date(ctx.now); out.push(new Date(d.getFullYear(), d.getMonth(), d.getDate() + i).getTime() + 1000); }
    for (const p of POSTS) if (p.at > ctx.now && p.at < ctx.now + 3 * DAY) out.push(p.at - 2 * 3600000, p.at + 1000);
    return [...new Set(out)].filter(at => at > ctx.now).sort((a, b) => a - b).map(at => ({ at, state: {} }));
  },
  relevantNow(ctx) { const p = nextOf(ctx); return !!p && ctx.now >= p.at - 2 * 3600000 && ctx.now < p.at + 4 * 3600000; },
  actions: {
    async posted(ctx) { const p = nextOf(ctx); if (p) { ctx.state.done = { ...doneOf(ctx), [p.i]: true }; ctx.state.last = p.i; } },
    async undo(ctx) { const done = { ...doneOf(ctx) }, keys = Object.keys(done).map(Number); if (!keys.length) return;
      const i = done[ctx.state.last] ? ctx.state.last : Math.max(...keys); delete done[i]; ctx.state.done = done; ctx.state.last = null; },
    async mark(ctx, a) { const done = { ...doneOf(ctx) }; if (a.value) { done[a.i] = true; ctx.state.last = a.i; } else delete done[a.i]; ctx.state.done = done; },
  },
  lockScreen: {
    circular: ctx => Gauge({ value: countOf(ctx), max: N, valueLabel: String(countOf(ctx)), label: "Posts", style: "circularCapacity" }),
    rectangular: ctx => { const p = nextOf(ctx); return VStack({ align: "leading", spacing: 0, ...LEFT },
      Text(p ? "Post " + whenOf(ctx, p).toLowerCase().replace(/^late$/, "now, it's late").replace(/^[a-z]{3} \d/, m => m[0].toUpperCase() + m.slice(1)) : "All posted", { font: 15, weight: "semibold", lineLimit: 1 }),
      Text(p ? p.short : "Instagram plan", { font: 15, lineLimit: 1 }),
      Text(p ? "at " + hourOf(ctx, p.at) : N + " of " + N, { font: 15, lineLimit: 1, color: "secondary" })); },
    inline: ctx => { const p = nextOf(ctx); return Text(p ? "Post " + p.short + " " + hourOf(ctx, p.at) : "All Instagram posts done"); },
  },
  extraWide: ctx => widget.render(ctx),
  render(ctx) {
    const f = ctx.family, small = f === "small", wide = f === "extraWide", xl = f === "extraLarge", w = ctx.width, h = ctx.height;
    const p = nextOf(ctx), n = countOf(ctx), due = !!p && ctx.now >= p.at, today = !!p && !due && whenOf(ctx, p) === "Today";
    const c = due ? DUE : BLUE, t = (s, font, weight = "regular", o = {}) => Text(String(s), { font, weight, color: c.ink, lineLimit: 1, ...o });
    const pill = (label, solid, o) => t(label, 15, "semibold", { color: solid ? c.ground : c.ink, height: 36, padding: { horizontal: solid ? 18 : 12 }, clip: "capsule", ...(solid ? { background: c.ink } : { border: { color: { color: c.ink, opacity: 0.45 }, width: 1 } }), ...o });
    const undo = Button({ action: "undo", hidden: !n }, Icon("arrow-bend-up-left", { label: "Undo", font: 17, color: c.ink, width: 36, height: 36, ...(small ? { frameAlign: "trailing" } : {}) }));
    const posted = o => (p ? Button({ action: "posted" }, pill("Posted", true, o)) : Button({ action: "undo" }, pill("Undo", true, o)));
    const when = p ? (due && whenOf(ctx, p) === "Today" ? "Post now" : whenOf(ctx, p)) : "Instagram";
    const value = p ? hourOf(ctx, p.at) : "Done";

    // The words and the controls: 122 tall in each family.
    const words = VStack({ align: "leading", spacing: 0, height: 122, ...LEFT },
      t(small ? when : when + " · " + n + " of " + N + " done", 15, "semibold", { height: 20, contentTransition: "numericText" }),
      HStack({ align: "baseline", spacing: 8, height: 36 }, t(value, 28, "bold", { accentable: true, fixedSize: true, contentTransition: "numericText" }),
        !small && today ? HStack({ spacing: 4 }, t("in", 15, "regular", { color: c.gray }), Text({ date: p.at, style: "relative", font: 15, color: c.gray, fixedSize: true, lineLimit: 1 })) : null),
      t(p ? (small ? p.short : p.name) : small ? N + " posts" : "The plan is complete", 15, "semibold", { height: 22, ...LEFT }),
      Spacer({ minLength: 0 }),
      HStack({ spacing: 8, margin: { leading: -4 } }, posted(small ? { width: 82, padding: 0 } : {}), small || !p ? null : Link(CAPTIONS, pill("Caption", false)), p ? undo : null));

    const D = small ? 64 : wide ? 116 : 130, bx = small ? w - 49 : wide ? w / 2 - 132 : w - 86;
    const picture = ZStack({ align: "topLeading", ...FULL, frameAlign: "topLeading" }, ZStack({ width: D, height: D, offset: { x: bx, y: small ? 14 : wide ? 20 : 16 } }, ball(p ? p.flag : "", D, due)));
    const root = { containerBackground: { linear: [c.ground, c.ground] }, tint: c.accent, color: c.ink, design: "rounded", fullBleed: true, padding: 0, align: "topLeading", ...FULL };
    if (small || f === "medium") return ZStack(root, picture, VStack({ padding: 20, ...FULL }, words));

    // The list: what is still to post first, then what is done.
    const room = (wide ? h - 40 : xl ? h - 40 - 122 - 12 - 105 - 12 : h - 40 - 122 - 16) - 32, fit = wide ? 6 : xl ? 7 : 4, rowH = Math.max(32, Math.floor(room / fit));
    // Days that are long past go last. The order never changes at a tap.
    const now = dayOf(ctx.now, ctx.timeZone), old = x => x.day < now - 1 && FIRST + N > now, order = [...POSTS.filter(x => !old(x)), ...POSTS.filter(old)];
    const row = x => { const on = !!doneOf(ctx)[x.i];
      return HStack({ spacing: 10, height: rowH, ...LEFT }, ball(x.flag, 26), t(x.name, 15, "semibold", { color: on ? c.gray : c.ink, ...LEFT }), t(sayDay(x.day, ctx.locale, { month: "short", day: "numeric" }), 15, "regular", { color: c.gray, fixedSize: true }),
        Toggle({ isOn: on, style: "check", action: "mark", args: { i: x.i }, tint: c.accent, font: 17, width: 32, height: Math.min(rowH, 36), label: (on ? "Posted, " : "Not posted, ") + x.name + ", " + sayDay(x.day, ctx.locale, { month: "short", day: "numeric" }) })); };
    const list = List({ id: "posts", spacing: 0 }, Header({ height: 32 }, t(n < N ? N - n + " to post" : "All posted", 17, "semibold", { contentTransition: "numericText", ...LEFT })), order.map(row));

    // The 14 days as 2 weeks. A dot fills when its day is posted.
    const cw = wide ? (w - 40 - 32) / 2 : w - 40, dot = cw / 10, weeks = VStack({ align: "leading", spacing: 8, width: cw, height: wide ? undefined : 105 },
      HStack({ spacing: dot / 2, width: cw }, POSTS.slice(1, 8).map(x => t(sayDay(x.day, ctx.locale, { weekday: "narrow" }), 13, "regular", { color: c.gray, width: dot }))),
      Dots({ data: POSTS.slice(1).map(x => (doneOf(ctx)[x.i] ? 1 : 0)), columns: 7, gap: 0.5, color: c.accent, empty: { color: c.ink, opacity: 0.25 }, today: p && p.day > FIRST ? p.day - FIRST - 1 : undefined, width: cw, height: dot * 2.5, label: "Days of the plan that are posted" }));
    if (wide) return ZStack(root, picture, HStack({ spacing: 32, padding: 20, align: "top", ...FULL }, VStack({ align: "leading", spacing: 0, width: cw, maxHeight: "infinity" }, words, Spacer({ minLength: 0 }), weeks), VStack({ width: cw, maxHeight: "infinity" }, list)));
    return ZStack(root, picture, VStack({ align: "leading", spacing: xl ? 12 : 16, padding: 20, ...FULL }, words, xl ? weeks : null, list));
  },
};
