let currentBoard = null;
const boardColors = {blue:"#375ace",rose:"#c8325a",mint:"#087c6b",gold:"#995706"};

function boardLive(b) {
  return b && currentBoard === b && sheet.open && b.stage.isConnected;
}

function boardPath(points) {
  return points.map(([x,y]) => x+","+y).join(" ");
}

function renderBoard(b) {
  if (!boardLive(b) || b.drag) return;
  const objects = [...b.items.values()].sort((a,c) => a.id-c.id);
  const notes = objects.filter(o => o.kind==="note");
  const ink = objects.filter(o => o.kind==="ink");
  const lines = ink.map(o =>
    `<polyline points="${boardPath(o.points)}" stroke="${boardColors[o.color]}"/>`).join("");
  const cards = notes.map(o => {
    const remove = b.writable && [o.author,b.owner].includes(S.me.id);
    return `<div class="wb-note wb-${o.color}" data-object="${o.id}"
       style="left:${100*o.x/1024}%;top:${100*o.y/600}%">
        <button type="button" class="wb-handle" ${b.writable ? "" : "disabled"}
          aria-label="Move note ${esc(o.text)}" title="Drag or use arrow keys">${esc(person(o.author).name)}</button>
        ${remove ? `<button type="button" class="plain" data-act="removeObject:${o.id}" aria-label="Remove note">${icon("x")}</button>` : ""}
        <div>${esc(o.text)}</div>
      </div>`;
  }).join("");
  b.stage.innerHTML = `<svg viewBox="0 0 1024 600" aria-label="${ink.length} pen strokes">
    ${lines}<polyline id="wb-preview"/></svg>${cards}`;
  const own = ink.filter(o => o.author===S.me.id);
  $("#wb-count").textContent = objects.length+" / 160 objects";
  $("#wb-state").textContent = b.writable ? "Saved · revision "+b.version : "Read only";
  $("#wb-tools").hidden = !b.writable;
  $("#wb-undo").disabled = !own.length;
  b.undo = own.at(-1);
  if (b.focus) {
    b.stage.querySelector('[data-object="'+b.focus+'"] .wb-handle')?.focus({preventScroll:true});
    b.focus = null;
  }
  icons();
}

// Serialize delta requests. A signal received in flight requests another pass.
async function refreshBoard() {
  const b = currentBoard;
  if (!boardLive(b)) return;
  if (b.loading) { b.again = true; return; }
  b.loading = true;
  try {
    do {
      b.again = false;
      const data = await api("board/"+b.room+"?since="+b.version);
      if (!boardLive(b)) return;
      if (data.ids) {
        const ids = new Set(data.ids);
        for (const id of b.items.keys()) if (!ids.has(id)) b.items.delete(id);
        for (const item of data.changes) b.items.set(item.id,item);
      }
      const changed = b.version!==data.version || b.writable!==data.writable;
      b.version = data.version;
      b.writable = data.writable;
      if (changed) renderBoard(b);
    } while (b.again);
  } catch (error) {
    if (boardLive(b)) {
      sheet.close();
      toast(error.message);
    }
  } finally { b.loading = false; }
}

async function saveBoard(b,data) {
  if (!boardLive(b) || !b.writable || b.saving) return;
  b.saving = true;
  $("#wb-state").textContent = "Saving…";
  try {
    await api("board/"+b.room,data);
    return true;
  } finally {
    b.saving = false;
    await refreshBoard();
    if (boardLive(b)) renderBoard(b);
  }
}

function notePosition(x,y) {
  return {x:Math.max(0,Math.min(800,Math.round(x))),y:Math.max(0,Math.min(470,Math.round(y)))};
}

function boardPointers(b) {
  const stage = b.stage;
  function point(e) {
    const box = stage.getBoundingClientRect();
    return [Math.max(0,Math.min(1024,Math.round((e.clientX-box.left)*1024/box.width))),
      Math.max(0,Math.min(600,Math.round((e.clientY-box.top)*600/box.height)))];
  }
  stage.onpointerdown = e => {
    if (!b.writable || b.saving || b.drag || e.button!==0) return;
    const card = e.target.closest(".wb-note");
    const [x,y] = point(e);
    if (card) {
      if (!e.target.closest(".wb-handle")) return;
      const obj = b.items.get(+card.dataset.object);
      b.focus = obj.id;
      b.drag = {card,obj,dx:x-obj.x,dy:y-obj.y};
    } else if (stage.classList.contains("drawing")) {
      b.drag = {points:[[x,y]],color:$("#wb-color").value};
      $("#wb-preview").setAttribute("stroke",boardColors[b.drag.color]);
    } else return;
    b.drag.pointer = e.pointerId;
    stage.setPointerCapture(e.pointerId);
  };
  stage.onpointermove = e => {
    const d = b.drag;
    if (!d || d.pointer!==e.pointerId) return;
    const [x,y] = point(e);
    if (d.card) {
      d.pos = notePosition(x-d.dx,y-d.dy);
      d.card.style.left = d.pos.x*100/1024+"%";
      d.card.style.top = d.pos.y*100/600+"%";
    } else {
      const last = d.points.at(-1);
      if (Math.hypot(x-last[0],y-last[1])<2) return;
      if (d.points.length===256) d.points = d.points.filter((_,i) => i%2===0);
      d.points.push([x,y]);
      $("#wb-preview").setAttribute("points",boardPath(d.points));
    }
  };
  stage.onpointerup = e => {
    const d = b.drag;
    if (!d || d.pointer!==e.pointerId) return;
    b.drag = null;
    if (d.pos) {
      b.focus = d.obj.id;
      saveBoard(b,{op:"move",id:d.obj.id,version:d.obj.version,...d.pos}).catch(err=>toast(err.message));
    } else if (d.points?.length>1) {
      saveBoard(b,{op:"add",kind:"ink",color:d.color,points:d.points}).catch(err=>toast(err.message));
    } else renderBoard(b);
  };
  stage.onlostpointercapture = e => {
    if (b.drag?.pointer===e.pointerId) { b.drag = null; renderBoard(b); }
  };
  stage.onkeydown = e => {
    const direction = {ArrowDown:[0,1],ArrowUp:[0,-1],ArrowLeft:[-1,0],ArrowRight:[1,0]}[e.key];
    if (!direction || !e.target.closest(".wb-handle")) return;
    e.preventDefault();
    const obj = b.items.get(+e.target.closest(".wb-note").dataset.object);
    const step = e.shiftKey ? 40 : 10;
    b.focus = obj.id;
    saveBoard(b,{op:"move",id:obj.id,version:obj.version,
      ...notePosition(obj.x+direction[0]*step,obj.y+direction[1]*step)}).catch(err=>toast(err.message));
  };
}

actions.openBoard = async () => {
  modal("Team whiteboard",`<section id="wb">
    <div class="wb-meta"><strong>${esc(S.groups.find(g=>g.r===rid)?.title)}</strong><span id="wb-state" role="status">Loading…</span><span id="wb-count"></span></div>
    <div id="wb-tools" hidden>
      <form id="boardNote">
        <select id="wb-color" name="color" aria-label="Ink and note colour">
          <option value="blue">Blue</option><option value="rose">Rose</option>
          <option value="mint">Mint</option><option value="gold">Gold</option>
        </select>
        <input name="text" required maxlength="80" aria-label="Note text" placeholder="Capture an idea…">
        ${submit("Add note")}
      </form>
      <div class="row">
        <button type="button" id="wb-pen" class="plain" data-act="boardPen" aria-pressed="false">${icon("pencil")} Draw</button>
        <button type="button" id="wb-undo" class="plain" data-act="undoStroke">${icon("rotate-ccw")} Undo my stroke</button>
        <small>Drag a note by its author or use arrow keys. Turn off Draw to scroll.</small>
      </div>
    </div>
    <div class="wb-scroll" tabindex="0" aria-label="Whiteboard canvas"><div id="wb-stage"></div></div>
  </section>`);
  const b = currentBoard = {room:rid, owner:R.creator, version:0, stage:$("#wb-stage"),items:new Map()};
  sheet.addEventListener("close",()=>{ if (currentBoard===b) currentBoard=null; },{once:true});
  boardPointers(b);
  await refreshBoard();
};
actions.boardPen = () => {
  const active = currentBoard.stage.classList.toggle("drawing");
  $("#wb-pen").setAttribute("aria-pressed",String(active));
};
forms.boardNote = async (d,f) => {
  const b = currentBoard;
  const notes = [...b.items.values()].filter(o=>o.kind==="note");
  const free = Array.from({length:16},(_,i)=>i).find(i =>
    notes.every(o => Math.abs(o.x-(28+(i%4)*248))>=222 ||
                     Math.abs(o.y-(25+Math.floor(i/4)*145))>=128));
  const idx = free ?? notes.length;
  const x = 28+(idx%4)*248, y = 25+(Math.floor(idx/4)%4)*145;
  if (free===undefined && notes.length>=16) toast("Drag the new note to a clear space.");
  if (await saveBoard(b,{op:"add",kind:"note",x,y,...d}) && boardLive(b)) {
    f.elements.text.value = "";
    b.stage.parentElement.scrollTo(x*b.stage.clientWidth/1024-30,y*b.stage.clientHeight/600-30);
  }
};
actions.removeObject = id => {
  const b = currentBoard, obj = b.items.get(+id);
  if (obj) return saveBoard(b,{op:"remove",id:obj.id,version:obj.version});
};
actions.undoStroke = () => {
  if (currentBoard.undo) return actions.removeObject(currentBoard.undo.id);
};
