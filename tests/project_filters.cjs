// Run the real view and action handlers without a server or browser.
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
let search = "", focused = "";
const ctx = vm.createContext({
  TextEncoder,
  Date: class extends Date {
    constructor(...args) { super(...(args.length ? args : ["2026-12-30T12:00:00Z"])); }
  },
  document: {
    addEventListener() {},
    querySelector(selector) { return {focus() { focused = selector; }}; },
  },
  window: {addEventListener() {}},
  setInterval() {},
  FormData: class { constructor() { return [["search", search]]; } },
  onCampus: id => id === 2 || id === 1,
});
const run = code => vm.runInContext(code, ctx);
run(fs.readFileSync(require.resolve("../web/app.js"), "utf8"));
run(`

  page = "Projects";
  const item = (id, title, deadline, saved, proposals, owner=2) => ({
    id, owner, state:"Published", terms:title, saved, proposals,
    t:{title, deadline, currency:"INR", budget:100, skills:"Python"}
  });
  S = {people:[], rooms:[], me:{id:1, profile:"{}"}, projects:[
    item(1,"Design","2027-01-06",true,0),
    item(2,"Math","2026-12-30",false,0),
    item(3,"Physics","2027-01-07",true,0),
    item(4,"Data","2026-12-31",true,1),
    item(5,"Expired","2026-12-29",true,0),
    item(6,"Elsewhere","2027-01-01",true,0,3)
  ]};
  render = () => {};
`);
function results(expected) {
  const html = run("views.Explore()");
  assert.deepEqual(Array.from(html.matchAll(/<h3>(.*?)<\/h3>/g), m => m[1]), expected);
  assert.ok(html.includes('role="status">' + expected.length + ' project' +
    (expected.length === 1 ? "" : "s") + '</small>'));
  return html;
}
const toggle = key => run("actions.projectQuick(" + JSON.stringify(key) + ")");
const all = ["Design", "Math", "Physics", "Data"];
results(all);
run("S.rooms = [{id:7, p:1, c:1, status:'Discussion', unread:2}, {id:8, p:4, c:1, archived:1, status:'Pending'}, {id:9, p:2, c:3}]");
const chats = results(all);
assert.match(chats, /go:Conversation:7" aria-label="Open chat · Discussion · 2 unread"/);
assert.match(chats, /go:Conversation:8" aria-label="Open chat · Pending"/);
assert.doesNotMatch(chats, /go:Conversation:9/);
toggle("contacted");
results(["Design", "Data"]);
toggle("unclaimed");
results(["Design"]);
toggle("unclaimed");
toggle("uncontacted");
assert.match(results(["Math", "Physics"]), /projectQuick:contacted" aria-pressed="false"/);
toggle("bookmarked");
results(["Physics"]);
run("S.projects[2].owner = 1");
results([]);
run("S.projects[2].owner = 2; S.rooms = []; actions.clear()");
results(all);
toggle("dueSoon");
results(["Design", "Math", "Data"]);
toggle("unclaimed");
results(["Design", "Math"]);
toggle("bookmarked");
assert.match(results(["Design"]), /projectQuick:bookmarked" aria-pressed="true"/);
assert.match(focused, /bookmarked/);
search = "Math";
toggle("dueSoon");
results([]);
toggle("bookmarked");
results(["Math"]);
search = "";
run("actions.clear()");
results(all);
run('actions.sort("Saved")');
results(["Design", "Physics", "Data"]);
toggle("bookmarked");
results(all);
toggle("bookmarked");
run('actions.sort("Urgent")');
results(["Data", "Design", "Physics"]);
console.log("Project filter checks passed");

run("actions.clear()");
assert.doesNotMatch(results(all), /Matches my skills/);
run(`
  S.me.profile = JSON.stringify({skills:" java, Java, C++, machine learning "});
  S.projects[0].t.skills = "JavaScript";
  S.projects[1].t.skills = "JAVA, Java";
  S.projects[2].t.skills = "C++, Machine   learning, SQL";
  S.projects[3].t.skills = "Java, Rust";
`);
run('actions.sort("Skill coverage")');
assert.match(results(["Math", "Physics", "Data", "Design"]), /1 of 1 listed skills match your profile/);
run('actions.sort("Newest")');
toggle("skillMatch");
results(["Math", "Physics", "Data"]);
run('actions.sort("For you")');
results(["Physics", "Math", "Data"]);
toggle("dueSoon");
results(["Math", "Data"]);
run("actions.clear(); S.projects[0].proposals = 4; actions.sort('Fewest proposals')");
results(["Math", "Physics", "Data", "Design"]);
console.log("Skill and proposal ranking checks passed");
run('actions.clear(); actions.discoveryPanel("skills")');
assert.match(results(all), /Java · 2 projects · On your profile/);
run('actions.focusSkill("Java")');
results(["Math", "Data"]);
toggle("unclaimed");
results(["Math"]);
run("actions.focusSkill()");
results(["Math", "Physics"]);
run('actions.clear(); actions.discoveryPanel("skills"); actions.projectDay("2026-12-31")');
assert.match(results(["Data"]), /Rust · 1 project/);
run('actions.clear(); S.projects[0].t.skills = "AI: ML, <svg>"; actions.discoveryPanel("skills")');
assert.match(results(all), /&#60;svg&#62;/);
run('actions.focusSkill("AI%3A%20ML")');
results(["Design"]);
run('actions.clear(); S.projects[0].t.skills = "JavaScript"');
console.log("Skill demand counts, selection, escaping and deadline scope passed");
assert.equal(run("match(S.projects[0])"), 0);
assert.equal(run("match(S.projects[1])"), 1);
assert.equal(run("match(S.projects[2])"), 2);

run(`
  const feedback = {focus() {}};
  document.querySelector = () => feedback;
  modal = (title, html) => { feedback.html = html; };
  S.projects[0].t.title = "<Design>";
  S.projects[1].saved = true;
  S.projects[2].t.deliverables = "A & B";
  actions.pickProjects();
`);
assert.match(run("feedback.html"), /&#60;Design&#62;/);
assert.doesNotMatch(run("feedback.html"), /Expired|Elsewhere/);
const compare = (first, second, third = "") => {
  ctx.selection = {first, second, third};
  run("feedback.textContent = ''; forms.compareProjects(selection)");
  return run("feedback.textContent || feedback.html");
};
assert.match(compare("1","1"), /Choose different/);
assert.match(compare("1","5"), /Choose different/);
assert.match(compare("1","6"), /Choose different/);
const pair = compare("1","2");
assert.match(pair, /7 days/);
assert.match(pair, /Due today/);
assert.match(pair, /<td>Java<\/td>/);
assert.match(pair, /<td>JavaScript<\/td>/);
assert.match(pair, /<td>0<\/td>/);
assert.match(compare("1","2","3"), /A &#38; B/);
run("S.projects[2].saved = false");
assert.match(compare("1","2","3"), /Choose different/);
run("S.projects[0].saved = S.projects[1].saved = false; actions.pickProjects()");
assert.match(run("feedback.html"), /Bookmark at least two/);
console.log("Saved project comparison checks passed");

run("actions.clear()");
const board = results(["&#60;Design&#62;", ...all.slice(1)]);
run('S.projects[0].t.title = "Design"');
assert.match(board, /2 projects due/);
assert.match(board, /31 Dec, 1 deadline/);
assert.match(board, /Due tomorrow/);
assert.match(board, /&#60;Design&#62;/);
assert.match(board, /Matches your profile/);
run('actions.projectDay("2026-12-31")');
results(["Data"]);
run('actions.projectDay("2026-12-31")');
results(all);
run('actions.projectWeek("next")');
assert.match(results(all), /2 projects due/);
run('actions.projectDay("2027-01-06")');
results(["Design"]);
run('actions.projectWeek("back")');
results(all);
run('actions.projectDay("2027-01-01")');
results([]);
run('actions.clear()');
results(all);
console.log("Deadline navigation, counts and escaping passed");

run('S.projects[3].saved = false; actions.deadlineExport()');
assert.match(run("feedback.html"), /Bookmark an open project/);
run('S.projects[0].saved = true; actions.deadlineExport()');
assert.match(run("feedback.html"), /2027-01-06/);
assert.doesNotMatch(run("feedback.html"), /Expired|Elsewhere|Physics/);
ctx.testTitle = "Café, AI; Project\\Plan\r\nBEGIN:VEVENT " + "अभ्यास".repeat(18);
run("S.projects[0].t.title = testTitle");
const file = run("projectCalendarFile(savedOpenProjects())");
assert.equal(file.split("\r\nBEGIN:VEVENT\r\n").length, 2);
assert.ok(file.endsWith("END:VCALENDAR\r\n"));
assert.ok(file.includes("DTSTART;VALUE=DATE:20270106\r\n"));
assert.ok(file.includes("CLASS:PRIVATE"));
assert.ok(file.replace(/\r\n /g,"").includes("Café\\, AI\\; Project\\\\Plan BEGIN:VEVENT " + "अभ्यास".repeat(18)));
for (const line of file.split("\r\n")) assert.ok(Buffer.byteLength(line) <= 75);
assert.equal(run("projectCalendarFile([])"), "");
assert.equal(run('projectCalendarFile([{id:1,t:{deadline:"2027-02-30"}}])'), "");
console.log("Calendar preview, date validation and UTF-8 export passed");

let downloaded;
ctx.Blob = Blob;
ctx.URL = {createObjectURL(blob) { downloaded = blob; return "blob:test"; }};
ctx.document.body = {append() {}};
ctx.document.createElement = () => ({click() {}, remove() {}});
ctx.setTimeout = () => {};
ctx.FormData = class { constructor(form) { this.form = form; } getAll() { return this.form; } };
run("sheet.close = () => {}; forms.deadlineFile({}, ['1','6'])");
assert.equal(downloaded, undefined);
assert.match(run("feedback.textContent"), /still open and saved/);
run("S.projects[3].saved = true; forms.deadlineFile({}, ['1'])");
assert.equal(downloaded.type, "text/calendar;charset=utf-8");
assert.equal(downloaded.size, Buffer.byteLength(file));
console.log("Calendar selection and stale bookmark checks passed");
