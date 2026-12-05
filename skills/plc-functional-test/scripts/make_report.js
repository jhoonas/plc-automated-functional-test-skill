// Builds the functional test report (.docx) from report.json and the images in img/ (img/hl/ when boxed).
// usage (in the work folder): node <skill>/scripts/make_report.js "My test report.docx" [--pdf] [--data report.json] [--img img]
// An output name ending in .pdf gives only a PDF; --pdf gives the .docx and a PDF next to it. The PDF is made by
// Microsoft Word on Windows, else by LibreOffice (soffice on the PATH, in its usual install folder, or in SOFFICE).
// Needs the "docx" npm package: run `npm install` once in <skill>/scripts, or set DOCX_MODULE to its folder.
// Branding comes from report.json "branding": { org, footer, logo (png path), accent (hex), font, page ("A4" | "letter") }.
const fs = require("fs");
const path = require("path");
const os = require("os");
const { spawnSync } = require("child_process");
const { pathToFileURL } = require("url");

const USAGE = "usage: node make_report.js [OUT.docx | OUT.pdf] [--pdf] [--data report.json] [--img img]\n" +
  "Builds the report from report.json (written by build_report_data.py) and the images in img/; " +
  "a boxed copy in img/hl/ is used when there is one.\n" +
  "OUT.pdf writes only a PDF; --pdf writes the .docx and a PDF next to it (needs Word on Windows, or LibreOffice).";
const args = process.argv.slice(2);
if (args.includes("-h") || args.includes("--help")) { console.log(USAGE); process.exit(0); }
function option(name, def) {
  const i = args.indexOf(name);
  if (i < 0) return def;
  if (i + 1 >= args.length) { console.error(name + " needs a value\n" + USAGE); process.exit(1); }
  return args.splice(i, 2)[1];
}
const DATA = path.resolve(option("--data", "report.json"));
const IMG = path.resolve(option("--img", "img"));
function flag(name) { const i = args.indexOf(name); if (i < 0) return false; args.splice(i, 1); return true; }
const PDF_TOO = flag("--pdf");
const OUT = path.resolve(args[0] || "report.docx");
const PDF_ONLY = /\.pdf$/i.test(OUT);

function loadDocx() {
  const tries = [process.env.DOCX_MODULE, path.join(process.cwd(), "node_modules", "docx"), path.join(__dirname, "node_modules", "docx")];
  for (const t of tries) { if (t && fs.existsSync(t)) return require(t); }
  try { return require("docx"); } catch (e) {
    console.error("The docx package was not found. Run `npm install` in " + __dirname + " or set DOCX_MODULE.");
    process.exit(1);
  }
}
const docx = loadDocx();
const {
  Document, Packer, Paragraph, TextRun, ImageRun, AlignmentType, LevelFormat, Table, TableRow, TableCell,
  WidthType, BorderStyle, ShadingType, PageBreak, Header, Footer, PageNumber, TabStopType, VerticalAlign,
} = docx;

if (!fs.existsSync(DATA)) { console.error(DATA + " not found: run build_report_data.py first"); process.exit(1); }
const R = JSON.parse(fs.readFileSync(DATA, "utf8"));
const B = R.branding || {};
const FONT = B.font || "Arial";
const INK = "222222", INK2 = "5F6368", RULE = "D9D9D9", BAND = "F5F5F5", OFF = "FFFFFF";
const ACCENT = (B.accent || "2F4F6F").replace("#", "");
const PAGE = (B.page || "A4").toLowerCase() === "letter" ? { width: 12240, height: 15840 } : { width: 11906, height: 16838 };
const MARGIN = 1440;
const TEXT_W = PAGE.width - 2 * MARGIN;
const IMG_W = Math.round(TEXT_W / 15);          // twips to px at 96 dpi; 15 is a constant
const PT = (p) => p * 2;

function t(text, o = {}) { return new TextRun({ text, font: FONT, size: PT(10), color: INK, ...o }); }
function runs(s, o = {}) {
  return String(s).split(/(\*\*[^*]+\*\*)/).filter(Boolean).map((p) =>
    p.startsWith("**") ? t(p.slice(2, -2), { ...o, bold: true }) : t(p, o));
}
const para = (s) => new Paragraph({ children: runs(s), spacing: { after: 100, line: 264 } });
const bullet = (s) => new Paragraph({ numbering: { reference: "bullets", level: 0 }, children: runs(s), spacing: { after: 50, line: 264 } });
const textBlock = (s) => (String(s).startsWith("- ") ? bullet(String(s).slice(2)) : para(s));
const h1 = (s) => new Paragraph({ style: "Heading1", children: [new TextRun({ text: s })] });
const h2 = (s) => new Paragraph({ style: "Heading2", children: [new TextRun({ text: s })] });
const label = (s) => new Paragraph({ children: [t(s, { bold: true })], spacing: { before: 100, after: 40 }, keepNext: true });
const asList = (v) => (v == null ? [] : Array.isArray(v) ? v : [v]);

function imgFile(name) {
  const hl = path.join(IMG, "hl", name + ".png");
  return fs.existsSync(hl) ? hl : path.join(IMG, name + ".png");
}
function pngSize(buf) { return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) }; }
function figure(name, caption) {
  const file = imgFile(name);
  if (!fs.existsSync(file)) { console.warn("missing image", name); return [para(`[missing image ${name}]`)]; }
  const buf = fs.readFileSync(file);
  const { w, h } = pngSize(buf);
  const width = Math.min(IMG_W, Math.max(Math.round(w * 0.42), 300));
  const height = w > 0 ? Math.round(h * width / w) : width;   // w > 0 for any real PNG; fallback keeps it defined
  return [
    new Paragraph({ keepNext: true, spacing: { before: 120, after: 60 },
      children: [new ImageRun({ type: "png", data: buf, transformation: { width, height } })] }),
    new Paragraph({ spacing: { after: 200 }, children: [t("Figure. ", { bold: true, size: PT(9) }), ...runs(caption, { size: PT(9) })] }),
  ];
}

const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const rule = { style: BorderStyle.SINGLE, size: 4, color: RULE };
const STATUS = { "Pass": "ok", "Fail": "bad", "Not reproducible": "part", "Not run": "na" };
const dots = {};
for (const k of ["ok", "part", "bad", "na"]) {
  const f = path.join(IMG, `_dot_${k}.png`);
  if (!fs.existsSync(f)) { console.error(f + " not found: run build_report_data.py with the same --img"); process.exit(1); }
  dots[k] = fs.readFileSync(f);
}

function cell(content, width, { head = false, fill = OFF, verdict = null } = {}) {
  let children;
  if (verdict) {
    children = [new Paragraph({ children: [
      new ImageRun({ type: "png", data: dots[STATUS[verdict]], transformation: { width: 9, height: 9 } }),
      t("  " + verdict, { bold: true, size: PT(8) })] })];
  } else {
    children = asList(content).map((s) => new Paragraph({ spacing: { after: 20 },
      children: head ? [t(s, { bold: true, color: "FFFFFF", size: PT(8) })] : runs(s, { size: PT(8) }) }));
  }
  return new TableCell({
    width: { size: width, type: WidthType.DXA }, verticalAlign: VerticalAlign.TOP,
    shading: { fill: head ? ACCENT : fill, type: ShadingType.CLEAR, color: "auto" },
    borders: { top: head ? none : rule, bottom: rule, left: none, right: none },
    margins: { top: 50, bottom: 50, left: 100, right: 100 }, children,
  });
}
function table(caption, cols, head, rows) {
  const out = [new Paragraph({ keepNext: true, spacing: { before: 120, after: 80 },
    children: [t("Table. ", { bold: true, size: PT(9) }), ...runs(caption, { size: PT(9) })] })];
  const trs = [new TableRow({ tableHeader: true, children: head.map((hd, i) => cell(hd, cols[i], { head: true })) })];
  rows.forEach((r, k) => trs.push(new TableRow({ cantSplit: true,
    children: r.map((v, i) => (v && v.verdict) ? cell(null, cols[i], { verdict: v.verdict, fill: k % 2 ? BAND : OFF })
      : cell(v, cols[i], { fill: k % 2 ? BAND : OFF })) })));
  out.push(new Table({ width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: cols, rows: trs,
    borders: { top: none, bottom: none, left: none, right: none, insideHorizontal: rule, insideVertical: none } }));
  out.push(new Paragraph({ spacing: { after: 120 }, children: [] }));
  return out;
}

const logo = B.logo && fs.existsSync(B.logo) ? fs.readFileSync(B.logo) : null;
function logoRun(maxW) {
  const { w, h } = pngSize(logo);
  const width = Math.min(maxW, w);
  return new ImageRun({ type: "png", data: logo, transformation: { width, height: w > 0 ? Math.round(h * width / w) : width } });
}
const all = R.groups.flatMap((g) => g.cases);
const idW = 800, resW = 1700;
const body = [];
if (logo) body.push(new Paragraph({ spacing: { after: 240 }, children: [logoRun(246)] }));
const m = / \d{4}-\d{2}-\d{2}$/.exec(R.title);
body.push(new Paragraph({ style: "Title", children: m
  ? [new TextRun({ text: R.title.slice(0, m.index) }), new TextRun({ text: R.title.slice(m.index + 1), break: 1 })]
  : [new TextRun({ text: R.title })] }));
if (R.subtitle) body.push(new Paragraph({ spacing: { after: 80 }, children: [t(R.subtitle, { size: PT(13), color: INK2 })] }));
asList(R.meta).forEach((line, i, arr) => body.push(new Paragraph({ spacing: { after: i === arr.length - 1 ? 320 : 20 }, children: runs(line, { size: PT(9), color: INK2 }) })));
body.push(h1("Summary"), ...asList(R.summary).map(textBlock));
body.push(h1("What was checked"),
  ...table(R.checkedCaption || "Every case and its result.", [idW, TEXT_W - idW - resW, resW], ["ID", "Case", "Result"],
    all.map((c) => [c.id, c.title, { verdict: c.verdict }])));
if (asList(R.intro).length) body.push(h1("How to read this report"), ...asList(R.intro).map(textBlock));
for (const g of R.groups) {
  body.push(new Paragraph({ children: [new PageBreak()] }), h1(g.title));
  for (const s of asList(g.note)) body.push(para(s));
  for (const c of g.cases) {
    body.push(h2(`${c.id}  ${c.title}`));
    body.push(new Paragraph({ spacing: { after: 80 }, keepNext: true, children: [
      new ImageRun({ type: "png", data: dots[STATUS[c.verdict]], transformation: { width: 11, height: 11 } }),
      t("  " + c.verdict, { bold: true }), ...(c.verdictNote ? [t(": "), ...runs(c.verdictNote)] : [])] }));
    body.push(label("How produced"), ...asList(c.produced).map(para));
    body.push(label("Expected"), ...asList(c.expected).map(para));
    body.push(label("Observed"), ...asList(c.observed).map(para));
    if (c.wayOut && asList(c.wayOut).length) body.push(label("Way out"), ...asList(c.wayOut).map(para));
    if (c.table) body.push(...table(c.table.caption, c.table.cols, c.table.head, c.table.rows));
    for (const s of c.shots || []) body.push(...figure(s.img, s.caption));
  }
}
if (asList(R.notes).length) {
  body.push(new Paragraph({ children: [new PageBreak()] }), h1(R.notesTitle || "Notes"), ...asList(R.notesIntro).map(para));
  for (const n of R.notes) body.push(h2(n.title), ...asList(n.text).map(textBlock));
}

const footer = () => new Footer({ children: [new Paragraph({
  tabStops: [{ type: TabStopType.RIGHT, position: TEXT_W }],
  children: [t(B.footer || "", { size: PT(8), color: INK2 }), t("\t", { size: PT(8) }),
    new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: PT(8), color: INK2 })] })] });
const header = new Header({ children: [new Paragraph({ children: logo ? [logoRun(136)] : [] })] });

const doc = new Document({
  creator: B.org || "", title: R.title,
  styles: {
    default: { document: { run: { font: FONT, size: PT(10), color: INK } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", next: "Normal", run: { font: FONT, size: PT(24), bold: true, color: INK }, paragraph: { spacing: { after: 120 } } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: PT(16), bold: true, color: ACCENT }, paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: PT(12), bold: true, color: INK }, paragraph: { spacing: { before: 320, after: 80 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 360, hanging: 240 } }, run: { font: FONT, color: INK } } }] }] },
  sections: [{
    properties: { titlePage: true, page: { size: PAGE, margin: { top: 1701, bottom: MARGIN, left: MARGIN, right: MARGIN, header: 600, footer: 567 } } },
    headers: { default: header, first: new Header({ children: [new Paragraph({ children: [] })] }) },
    footers: { default: footer(), first: footer() },
    children: body,
  }],
});
// Word through COM: open the .docx read-only, export it as PDF with heading bookmarks, close it unsaved.
// Word is quit only when no other document is open, so a Word session the user has open is left alone.
const PS_WORD = `$ErrorActionPreference = 'Stop'
$w = New-Object -ComObject Word.Application
$alerts = $w.DisplayAlerts
try {
  $w.DisplayAlerts = 0
  $d = $w.Documents.Open($env:REPORT_DOCX, $false, $true, $false)
  try { $d.ExportAsFixedFormat($env:REPORT_PDF, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1, $true, $true, $false) }
  finally { $d.Close(0) }
} finally {
  $w.DisplayAlerts = $alerts
  if ($w.Documents.Count -eq 0) { $w.Quit() }
}`;

function findSoffice() {
  const fixed = [process.env.SOFFICE, "C:\\Program Files\\LibreOffice\\program\\soffice.exe",
    "C:\\Program Files (x86)\\LibreOffice\\program\\soffice.exe", "/Applications/LibreOffice.app/Contents/MacOS/soffice"];
  for (const f of fixed) if (f && fs.existsSync(f)) return f;
  for (const name of ["soffice", "libreoffice"]) {
    const r = spawnSync(name, ["--version"], { timeout: 60000, encoding: "utf8" });
    if (r.status === 0) return name;
  }
  return null;
}

function firstLine(r) {
  if (r.error) return r.error.code === "ETIMEDOUT" ? "timed out" : r.error.message;
  const s = ((r.stderr || "") + (r.stdout || "")).trim();
  return s ? s.split(/\r?\n/).find((l) => l.trim()) : "exit code " + r.status;
}

// Returns the converter used, or null with the reasons in errors.
function toPdf(docx, pdf, errors) {
  if (process.platform === "win32") {
    const r = spawnSync("powershell", ["-NoProfile", "-NonInteractive", "-EncodedCommand", Buffer.from(PS_WORD, "utf16le").toString("base64")],
      { env: { ...process.env, REPORT_DOCX: docx, REPORT_PDF: pdf }, timeout: 300000, encoding: "utf8" });
    if (r.status === 0 && fs.existsSync(pdf)) return "Word";
    errors.push("Word: " + firstLine(r));
  }
  const soffice = findSoffice();
  if (!soffice) { errors.push("LibreOffice: soffice not found (install it, or set SOFFICE to its path)"); return null; }
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "report-pdf-"));
  try {
    // A separate profile lets the conversion run while another LibreOffice window is open.
    const r = spawnSync(soffice, ["--headless", "-env:UserInstallation=" + pathToFileURL(path.join(tmp, "profile")).href,
      "--convert-to", "pdf", "--outdir", tmp, docx], { timeout: 300000, encoding: "utf8" });
    const made = path.join(tmp, path.basename(docx).replace(/\.docx$/i, "") + ".pdf");
    if (fs.existsSync(made)) { fs.copyFileSync(made, pdf); return "LibreOffice"; }
    errors.push("LibreOffice: " + firstLine(r));
    return null;
  } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
}

function writeOrExit(file, buf) {
  try { fs.writeFileSync(file, buf); } catch (e) {
    if (e.code === "EBUSY" || e.code === "EPERM") { console.error(file + " is open in another program. Close it or give another file name."); process.exit(1); }
    throw e;
  }
}

Packer.toBuffer(doc).then((buf) => {
  const mb = (buf.length / 1e6).toFixed(1);   // 1e6 is a constant
  if (!PDF_ONLY) { writeOrExit(OUT, buf); console.log("wrote", OUT, mb, "MB"); }
  if (!PDF_ONLY && !PDF_TOO) return;
  const pdf = PDF_ONLY ? OUT : OUT.replace(/\.docx$/i, "") + ".pdf";
  if (fs.existsSync(pdf)) {
    try { fs.unlinkSync(pdf); } catch (e) { console.error(pdf + " is open in another program. Close it or give another file name."); process.exit(1); }
  }
  let docx = OUT, tmp = null;
  if (PDF_ONLY) {
    tmp = fs.mkdtempSync(path.join(os.tmpdir(), "report-"));
    docx = path.join(tmp, path.basename(OUT).replace(/\.pdf$/i, "") + ".docx");
    fs.writeFileSync(docx, buf);
  }
  const errors = [];
  const how = toPdf(docx, pdf, errors);
  if (how) console.log("wrote", pdf, "(by " + how + ")");
  else {
    console.error("no PDF made:\n  " + errors.join("\n  "));
    if (PDF_ONLY) {
      const keep = OUT.replace(/\.pdf$/i, "") + ".docx";
      writeOrExit(keep, buf);
      console.error("the report is in " + keep);
    }
  }
  if (tmp) fs.rmSync(tmp, { recursive: true, force: true });
  if (!how) process.exit(1);
});
