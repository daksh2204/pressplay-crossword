'use strict';

const $ = s => document.querySelector(s);
const all = s => [...document.querySelectorAll(s)];
const escapeHTML = value => String(value).replace(/[&<>"']/g, c => ({
  '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
})[c]);
const glyphs = {
  help:'<circle cx="12" cy="12" r="9.5"/><path d="M9 9a3 3 0 1 1 5 2.25C13 12 12 12 12 14m0 3h.01"/>',
  calendar:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18m-13 5h2v2H8z"/>',
  down:'<path d="m6 9 6 6 6-6"/>',
  pause:'<path d="M8 6v12m8-12v12" stroke-width="4"/>',
  play:'<path d="M6 4v16l13-8Z" fill="currentColor"/>',
  check:'<circle cx="12" cy="12" r="9.5"/><path d="m8 12 3 3 5-6"/>',
  reveal:'<path d="M1.5 12Q12-5 22.5 12 12 29 1.5 12Z"/><circle cx="12" cy="12" r="3"/>',
  reset:'<path d="M3 4v6h6M3 10a9 9 0 1 1 1.2 7"/>',
  across:'<path d="M3 12h18m-7-7 7 7-7 7"/>',
  vertical:'<path d="M12 3v18m-7-7 7 7 7-7"/>',
  sources:'<rect x="3" y="4" width="15" height="16" rx="1"/><path d="M18 9h3v9q0 2-2 2H16M7 8h7m-7 4h7m-7 4h4"/>',
  close:'<path d="m5 5 14 14M5 19 19 5"/>',
  back:'<path d="m15 5-7 7 7 7"/>',
  next:'<path d="m9 5 7 7-7 7"/>',
  erase:'<path d="M21 5H9l-7 7 7 7h12zM11 9l6 6m0-6-6 6"/>',
  external:'<path d="M6 18 18 6H8m10 0v10"/>',
  keyboard:'<rect x="1" y="5" width="22" height="14" rx="2"/><path d="M5 9h.1m3.5 0h.1m3.4 0h.1m3.4 0h.1m3.4 0h.1M5 12h.1m3.5 0h.1m3.4 0h.1m3.4 0h.1m3.4 0h.1M8 15h8"/>'
};
function icon(name) {
  return `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${glyphs[name]}</svg>`;
}
function button(action,label,symbol,cls='') {
  return `<button data-action="${action}" class="${cls}" aria-label="${label}" title="${label}">${icon(symbol)}${cls.includes('icon-only')?'':label}</button>`;
}
const names = ['Sports','Entertainment','Current affairs'];
const ids = ['sports_fan','entertainment_fan','current_affairs_fan'];
const limits = [3,4,6];
const sections = {play:'The Daily Crossword',replay:'Agent replay',learning:'Learning report'};
const dialog = $('dialog');
const main = $('main');
let data, editions, puzzle, words, solution, page, current, position, cells, state, storageKey;
let errors = new Set(), paused = false, editionIndex = 0, person = 0, step = 0, auto, toastTimer;
const byId = id => words.find(w => w.id === id);
const formatTime = s => [Math.floor(s/60),s%60].map(n => String(n).padStart(2,'0')).join(':');
const date = (iso,short=false) => new Date(iso+'T12:00:00').toLocaleDateString('en-US',
  short ? {month:'short',day:'numeric'} : {weekday:'long',month:'long',day:'numeric',year:'numeric'});
const scoreClass = n => n >= 5 && n <= 6 ? 'target' : '';
function toast(message) {
  clearTimeout(toastTimer);
  $('#toast').textContent = message;
  toastTimer = setTimeout(() => $('#toast').textContent='',3300);
}
function save() {
  try { localStorage.setItem(storageKey, JSON.stringify(state)); } catch { /* Private mode */ }
}
function freshState() {
  return {letters:{},revealed:[],seconds:0,done:false,started:false};
}
function loadEdition(index) {
  editionIndex = index;
  puzzle = editions[index];
  solution = puzzle.grid.join('');
  words = puzzle.words.map(w => ({
    ...w, cells:Array.from(w.answer, (_,i) => (w.row-1)*9+w.col-1+i*(w.direction==='across'?1:9))
  })).sort((a,b) => a.direction.localeCompare(b.direction) || parseInt(a.id)-parseInt(b.id));
  storageKey = 'pressplay:'+puzzle.news_date+':'+solution;
  state = freshState();
  try { Object.assign(state,JSON.parse(localStorage.getItem(storageKey))); } catch { /* Start clean */ }
  current = words.find(w => w.cells.some(i=>!state.letters[i])) || words[0];
  position = current.cells.find(i=>!state.letters[i]) ?? current.cells[0];
  errors.clear();
  step = 0;
  paused = false;
}
function editionPicker() {
  return `<label class="picker">${icon('calendar')}<span>${date(puzzle.news_date)}</span>${icon('down')}
    <select id="edition" aria-label="Choose edition">${editions.map((p,i) =>
      `<option value="${i}" ${i===editionIndex?'selected':''}>${i<data.puzzles.length?'Final':'Training'} · ${date(p.news_date)}</option>`).join('')}</select></label>`;
}
function render() {
  stopReplay();
  step = 0;
  $('#toast').textContent = '';
  if (dialog.open) dialog.close();
  page = Object.hasOwn(sections,location.hash.slice(1)) ? location.hash.slice(1) : 'play';
  document.title = sections[page]+' — Pressplay';
  all('nav a').forEach(a => a.hash === '#'+page ? a.setAttribute('aria-current','page') : a.removeAttribute('aria-current'));
  main.innerHTML = `<div class="title-row"><h1>${sections[page]}<i>.</i></h1>${page==='learning'?'<div class="mono">5 training rounds &nbsp; / &nbsp; 3 test days</div>':editionPicker()}</div>`;
  if (page==='learning') renderLearning();
  else if (page==='replay') renderReplay();
  else renderPlay();
}
function board(playable) {
  return `<div class="board" aria-label="Crossword grid" role="group">${Array.from(solution,(letter,i)=>{
    if (letter==='#') return '<span class="block"></span>';
    const n = words.find(w => w.cells[0]===i);
    const tag = playable?'button':'span';
    return `<${tag} class="cell" data-cell="${i}" tabindex="-1">${n?`<small>${parseInt(n.id)}</small>`:''}<b></b></${tag}>`;
  }).join('')}</div>`;
}
function paint(letters,active,focus,showErrors=false) {
  for(const cell of cells) {
    const i = +cell.dataset.cell;
    const char = letters[i] || '';
    cell.querySelector('b').textContent = char;
    cell.classList.toggle('highlight',!!active?.cells.includes(i));
    cell.classList.toggle('focus', i===focus);
    cell.classList.toggle('wrong',showErrors && errors.has(i));
    cell.classList.toggle('revealed',showErrors && state.revealed.includes(i));
    if(showErrors) {
      cell.tabIndex = i===focus ? 0 : -1;
      cell.disabled = state.done;
      cell.setAttribute('aria-label',`Row ${Math.floor(i/9)+1}, column ${i%9+1}, ${char || 'blank'}${i===focus&&active?', '+active.id+' '+active.clue:''}`);
    }
  }
}
function clueList(direction) {
  const items = words.filter(w=>w.direction===direction);
  return `<section class="clues"><h2>${icon(direction==='across'?'across':'vertical')}${direction==='across'?'Across':'Down'}</h2>
    ${items.map(w=>`<button data-word="${w.id}"><strong>${parseInt(w.id)}</strong><span>${escapeHTML(w.clue)}</span><small>${w.cells.length}</small></button>`).join('')}</section>`;
}
function keyboard() {
  return `<div class="keyboard">${['QWERTYUIOP','ASDFGHJKL','ZXCVBNM'].map((row,i) =>
    `<div>${i===2?button('advance','Next clue','across','icon-only'):''}${Array.from(row,c=>`<button data-key="${c}">${c}</button>`).join('')}${i===2?button('delete','Delete letter','erase','icon-only'):''}</div>`
  ).join('')}</div>`;
}
function renderPlay() {
  main.insertAdjacentHTML('beforeend',`
    <div class="spread">
      <div class="game">
        <div class="toolbar">
          <button data-action="pause" id="timer" aria-label="Pause puzzle"><span>${formatTime(state.seconds)}</span>${icon('pause')}</button>
          ${button('check','Check','check')}${button('reveal','Reveal','reveal')}${button('reset','Reset','reset')}
        </div>
        <div class="frame">${board(true)}</div>
        <div class="prompt">${button('previous','Previous clue','back','icon-only')}<div aria-live="polite"></div>${button('advance','Next clue','next','icon-only')}</div>
        ${keyboard()}
        <div class="underboard"><span id="progress"></span>${button('sources','News sources','sources')}</div>
      </div>
      <div class="list">${clueList('across')}${clueList('down')}</div>
    </div>
    <footer>${icon('keyboard')}<kbd>Tab</kbd> Next clue <kbd>Space</kbd> Switch direction <kbd>← ↑ ↓ →</kbd> Move</footer>`);
  cells = all('.cell');
  updatePlay();
}
function updatePlay(focus=false) {
  paint(state.letters,state.done?null:current,state.done?-1:position,true);
  for(const row of all('[data-word]')) {
    const w = byId(row.dataset.word);
    row.classList.toggle('selected',!state.done && w===current);
    row.classList.toggle('filled',w.cells.every(i=>state.letters[i]));
  }
  $('.prompt div').innerHTML = state.done?'Crossword complete':`<strong>${current.id}</strong> ${escapeHTML(current.clue)} (${current.cells.length})`;
  const count = words.filter(w=>w.cells.every(i=>state.letters[i])).length;
  $('#progress').innerHTML = '<span class="segments" aria-hidden="true">'+words.map((_,i)=>`<i class="${i<count?'full':''}"></i>`).join('')+'</span>'+(state.done?'Completed in '+formatTime(state.seconds):count+' of 8 words filled');
  main.classList.toggle('complete',state.done);
  for (const b of all('#timer,[data-action="check"],[data-action="reveal"]')) b.disabled=state.done;
  if(focus && !state.done) $('.focus').focus({preventScroll:true});
}
function select(w,i) {
  if(state.done || !w) return;
  current=w;
  position=i ?? w.cells.find(k=>!state.letters[k]) ?? w.cells[0];
  updatePlay(true);
}
function advance(delta,skipFilled=false) {
  const index = words.indexOf(current);
  for(let j=1;j<=words.length;j++) {
    const w=words[(index+j*delta+words.length)%words.length];
    if(!skipFilled || w.cells.some(i=>!state.letters[i])) return select(w);
  }
  updatePlay(true);
}
function keyInput(key) {
  if(state.done || paused || dialog.open) return;
  const offset = current.cells.indexOf(position);
  if (key===' ' || key==='Enter') {
    select(words.find(w=>w!==current && w.cells.includes(position)),position);
  } else if (key.startsWith('Arrow')) {
    const delta = {ArrowLeft:-1,ArrowRight:1,ArrowUp:-9,ArrowDown:9}[key];
    const dir = Math.abs(delta)===1 ? 'across' : 'down';
    if(dir!==current.direction) {
      const turn = words.find(w=>w.direction===dir && w.cells.includes(position));
      if(turn) return select(turn,position);
    }
    for (let i=position+delta;i>=0&&i<81;i+=delta) {
      if(dir==='across' && Math.floor(i/9)!==Math.floor(position/9)) break;
      if(solution[i]!=='#') return select(words.find(w=>w.direction===dir&&w.cells.includes(i)) || words.find(w=>w.cells.includes(i)),i);
    }
  } else if (key==='Backspace'||key==='Delete') {
    if(key==='Backspace' && (!state.letters[position] || state.revealed.includes(position)) && offset>0) position=current.cells[offset-1];
    if(!state.revealed.includes(position)) delete state.letters[position];
    errors.delete(position);
    save();
    updatePlay(true);
  } else if (/^[a-z]$/i.test(key)) {
    state.started=true;
    if(!state.revealed.includes(position)) state.letters[position]=key.toUpperCase();
    errors.delete(position);
    save();
    if (checkDone()) return;
    const next = current.cells.slice(offset+1).find(i=>!state.letters[i]) ?? current.cells.find(i=>!state.letters[i]);
    if(next!==undefined) select(current,next);
    else if(words.some(w=>w.cells.some(i=>!state.letters[i]))) advance(1,true);
    else {
      select(current,current.cells[offset+1]??position);
      toast('All squares filled. Check the puzzle for mistakes.');
    }
  }
}
function checkDone() {
  if(!words.every(w=>w.cells.every(i=>state.letters[i]===solution[i]))) return false;
  state.done=true;
  save();
  updatePlay();
  modal('Crossword complete',`<p>You finished all eight words in ${formatTime(state.seconds)} with ${state.revealed.length} revealed letters.</p>${button('sources','Read the stories','sources','primary')}${button('new','Another edition','across')}`);
  return true;
}
function modal(title,html) {
  stopReplay();
  dialog.innerHTML = `${button('close','Close','close','icon-only')}<h2 id="dialog-title">${title}</h2>${html}`;
  if(!dialog.open) dialog.showModal();
}
function sources() {
  modal('News sources',`<p>These headlines may give away answers.</p><details><summary>Show the eight stories</summary>${words.map(w=>{
    const url = new URL(w.source.url);
    if(!['http:','https:'].includes(url.protocol)) return '';
    return `<a class="story" href="${escapeHTML(url.href)}" target="_blank" rel="noopener noreferrer"><strong>${w.id}</strong><span>${escapeHTML(w.source.title)}<small>${escapeHTML(url.hostname)} · ${date(w.source.published_date,true)}</small></span>${icon('external')}</a>`;
  }).join('')}</details>`);
}
function assist(action,scope) {
  const keys = scope==='letter'?[position]:scope==='word'?current.cells:cells.map(c=>+c.dataset.cell);
  dialog.close();
  if(action==='check') {
    const wrong = keys.filter(i=>state.letters[i] && state.letters[i]!==solution[i]);
    wrong.forEach(i=>errors.add(i));
    toast(!keys.some(i=>state.letters[i])?'Enter a letter first.':wrong.length?`${wrong.length} incorrect ${wrong.length===1?'letter':'letters'} marked.`:'All entered letters here are correct.');
  } else {
    state.started=true;
    for (const i of keys) {
      if (state.letters[i]!==solution[i]) state.revealed.push(i);
      state.letters[i]=solution[i];
      errors.delete(i);
    }
    save();
    if(checkDone()) return;
    return advance(1,true);
  }
  updatePlay(true);
}
function stopReplay() {
  clearInterval(auto);
  auto=null;
  const b=$('[data-action="auto"]');
  if(b) b.innerHTML=icon('play')+(step===play().attempts.length?'Replay':'Play');
}
function play() { return puzzle.plays.find(p=>p.persona===ids[person]); }
function renderReplay() {
  main.classList.remove('complete');
  main.insertAdjacentHTML('beforeend',`
    <div class="spread replay">
      <div class="game">${board(false)}
        <div class="controls">${button('auto','Play','play','primary')}
          ${button('prevStep','Previous attempt','back','icon-only')}
          <input type="range" id="step" min="0" value="0" aria-label="Attempt">
          ${button('nextStep','Next attempt','next','icon-only')}
          <span id="counter" class="mono"></span>
        </div>
      </div>
      <section><div class="fans">${names.map((name,i)=>`<button data-person="${i}" aria-pressed="${person===i}">${name}</button>`).join('')}</div>
        <p class="policy"></p><div id="stats" aria-live="polite"></div>
        <div id="history"></div>
        ${button('sources','News sources','sources')}
      </section>
    </div>`);
  cells=all('.cell');
  updateReplay();
}
function updateReplay() {
  const {attempts,gave_up}=play();
  const letters={},solved=new Set();
  let active,streak=0;
  $('#step').max=attempts.length;
  $('#step').value=step;
  $('#counter').textContent=step+' / '+attempts.length;
  $('[data-action="prevStep"]').disabled=!step;
  $('[data-action="nextStep"]').disabled=step===attempts.length;
  $('.policy').textContent='Reads full '+names[person].toLowerCase()+' articles and only headlines elsewhere. Stops after '+limits[person]+' consecutive misses.';
  $('#history').innerHTML=attempts.map((a,j)=>{
    const w=byId(a.word),correct=a.guess===w.answer;
    if(j<step) {
      active=w;
      if(correct) {
        w.cells.forEach((k,i)=>letters[k]=a.guess[i]);
        solved.add(w.id);
        streak=0;
      } else streak++;
    }
    return `<button class="${j===step-1?'selected':''}" data-attempt="${j+1}"><strong>${w.id}</strong><span>${escapeHTML(w.clue)}</span><small class="${j>=step?'':correct?'correct':'miss'}">${j>=step?'—':escapeHTML(a.guess||'Pass')+' '+(correct?'✓':'×')}</small></button>`;
  }).join('');
  $('#stats').innerHTML=`<strong>${solved.size}/8 solved</strong> <span>${step===attempts.length?(gave_up?'Gave up':'Finished'):'Miss streak '+streak+' / '+limits[person]}</span>`;
  paint(letters,active);
  if(step===attempts.length || !auto) stopReplay();
}
function renderLearning() {
  main.classList.remove('complete');
  const scores=p=>ids.map(id=>p.plays.find(x=>x.persona===id).words_solved);
  const finals=data.puzzles.map(scores);
  const count=rows=>rows.flat().filter(n=>scoreClass(n)).length;
  main.insertAdjacentHTML('beforeend',`
    <div class="report">
      <section><h2>Training rounds</h2>
        <p>Each reader aims to solve 5 or 6 words out of 8. Select a round to see how the creator responded.</p>
        <div class="matrix"><div class="columns"><span>Round</span>${names.map(n=>`<span>${n}</span>`).join('')}</div>
          ${data.log.map((entry,i)=>`<button data-round="${i}"><strong>0${i+1}</strong>${entry.scores.map(n=>`<span class="${scoreClass(n)}">${n}<i style="width:${n*12.5}%"></i></span>`).join('')}</button>`).join('')}
        </div><div class="legend"><span>On target</span> Off target</div>
      </section>
      <section id="change" aria-live="polite"></section>
    </div>
    <section class="results"><h2>Three unseen news days</h2>
      <p>On the same dates, the baseline reached the target in <b>${count(data.baseline)} of 9</b> plays. The trained creator reached it in <b>${count(finals)} of 9</b>.</p>
      <div class="table"><table><thead><tr><th>Baseline → Trained</th>${names.map(n=>`<th>${n}</th>`).join('')}</tr></thead>
      <tbody>${finals.map((row,i)=>`<tr><th><button data-replay="${i}">${date(data.puzzles[i].news_date,true)} ${icon('external')}</button></th>${row.map((n,j)=>`<td>${data.baseline[i][j]} → <b class="${scoreClass(n)}">${n}</b></td>`).join('')}</tr>`).join('')}</tbody></table></div>
    </section>`);
  displayRound(data.log.length-1);
}
function displayRound(i) {
  all('[data-round]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.round===i));
  const entry=data.log[i];
  const percent=n=>(n*100).toFixed(1)+'%';
  const clues=(n,type)=>`${n} ${type} clue${n===1?'':'s'}`;
  const revised=entry.revised_headlines;
  const comparison=Number.isInteger(revised) && revised!==entry.headlines
    ? ` Ranking the same grids again after round ${i+1} would ${revised<entry.headlines?'reduce':'increase'} the headline count <strong>from ${entry.headlines} to ${revised}</strong>.`
    : '';
  const estimates=entry.headlines===undefined ? `<p>${escapeHTML(entry.change)}</p>` :
    `<p>The creator used ${clues(entry.headlines,'headline')} and ${clues(entry.details,'article')} to update its estimate of how often a reader solves each type.${comparison}</p>
     <table class="rates"><thead><tr><th>Clue type</th><th>Before</th><th>After</th></tr></thead>
     <tbody>${['Headline','Detail in a favorite topic','Detail outside it'].map((label,j)=>
       `<tr><th>${label}</th><td>${percent(entry.before[j])}</td><td>${percent(entry.after[j])}</td></tr>`).join('')}</tbody></table>`;
  $('#change').innerHTML=`<div class="mono">Round 0${i+1} &nbsp; / &nbsp; ${date(entry.date,true)}</div>
    <h2>What changed</h2>${estimates}
    <button class="primary" data-replay="${data.puzzles.length+i}">${icon('play')} Replay this round</button>`;
}
function handleAction(action) {
  switch(action) {
    case 'help':
      modal('How to play',`<p>Fill eight connected words using news from the selected day. The number beside a clue gives the answer length.</p>
        <p>Choose a clue or square and type your answer. Tap a crossing twice to change direction. The clock starts on your first letter.</p>
        <p>Use <b>Tab</b> for the next clue, <b>Shift + Tab</b> to go back, <b>Space</b> to turn and the <b>arrow keys</b> to move. Press <b>Escape</b> to leave the grid.</p>
        <p>Check marks errors in red. Reveal locks letters and marks them with an orange corner. Agent replay and the news sources may contain spoilers.</p>`);
      break;
    case 'close': dialog.close(); break;
    case 'pause':
      paused=true;
      modal('Puzzle paused',`<p>Elapsed time &nbsp; ${formatTime(state.seconds)}</p>${button('close','Resume','play','primary')}`);
      break;
    case 'reset':
      modal('Start over?',`<p>This clears your letters and time for this edition.</p>${button('confirm','Reset puzzle','reset','primary')}${button('close','Cancel','close')}`);
      break;
    case 'confirm':
      state=freshState(); save(); loadEdition(editionIndex); render(); break;
    case 'check':
    case 'reveal':
      modal(action==='check'?'Check entries':'Reveal answers',
        (action==='reveal'?'<p>Revealed letters will be locked until you reset.</p>':'')+
        ['letter','word','puzzle'].map(scope=>`<button data-assist="${action}" data-scope="${scope}">${scope==='puzzle'?'Whole':'Current'} ${scope}${icon('across')}</button>`).join(''));
      break;
    case 'sources': sources(); break;
    case 'new': loadEdition((editionIndex+1)%editions.length); render(); break;
    case 'previous': advance(-1); break;
    case 'advance': advance(1); break;
    case 'delete': keyInput('Backspace'); break;
    case 'prevStep': stopReplay(); step--; updateReplay(); break;
    case 'nextStep': stopReplay(); step++; updateReplay(); break;
    case 'auto':
      if(auto) return stopReplay();
      if(step===play().attempts.length) step=0;
      $('[data-action="auto"]').innerHTML=icon('pause')+'Pause';
      auto=setInterval(()=>{ step++; updateReplay(); },1350);
      step++; updateReplay(); break;
  }
}
document.addEventListener('click',e=>{
  const b=e.target.closest('button');
  if(!b || b.disabled) return;
  const d=b.dataset;
  if (d.action) handleAction(d.action);
  else if(d.cell) {
    const i=+d.cell,options=words.filter(w=>w.cells.includes(i));
    select((position===i?options.find(w=>w!==current):options.find(w=>w===current)) || options[0],i);
  } else if(d.word) {
    select(byId(d.word));
    if(matchMedia('(max-width: 760px)').matches) $('.game').scrollIntoView({block:'nearest'});
  } else if(d.key) keyInput(d.key);
  else if(d.assist) assist(d.assist,d.scope);
  else if(d.person) { stopReplay(); person=+d.person; render(); }
  else if(d.attempt) { stopReplay(); step=+d.attempt; updateReplay(); }
  else if(d.round) displayRound(+d.round);
  else if(d.replay) { loadEdition(+d.replay); location.hash='replay'; window.scrollTo(0,0); }
});
document.addEventListener('keydown',e=>{
  if(page!=='play'||state.done||dialog.open||e.altKey||e.ctrlKey||e.metaKey) return;
  const inGrid=e.target.matches('.cell');
  if(inGrid && e.key==='Tab') {
    e.preventDefault(); advance(e.shiftKey?-1:1);
  } else if (inGrid&&e.key==='Escape') $('[data-action="reset"]').focus();
  else if ((inGrid || e.target===document.body) && /^(Arrow(Up|Down|Left|Right)|[A-Za-z ]|Backspace|Delete|Enter)$/.test(e.key)) {
    e.preventDefault(); keyInput(e.key);
  }
});
document.addEventListener('change',e=>{
  if(e.target.id==='edition') { loadEdition(+e.target.value); render(); }
});
document.addEventListener('input',e=>{
  if(e.target.id==='step') { stopReplay(); step=+e.target.value; updateReplay(); }
});
dialog.addEventListener('close',()=>{ paused=false; });
setInterval(()=>{
  if(page==='play' && state.started && !state.done && !document.hidden && !dialog.open) {
    $('#timer span').textContent=formatTime(++state.seconds);
    save();
  }
},1000);
$('[data-icon]').innerHTML=icon('help');
async function getData() {
  if (window.PRESSPLAY_DATA) return window.PRESSPLAY_DATA;
  const r = await fetch('./data.json',{cache:'no-store'});
  if(!r.ok) throw Error('No local puzzle set');
  return r.json();
}
getData().catch(getData).then(result=>{
  data=result;
  editions=[...data.puzzles,...data.training];
  if(!data.puzzles.length) throw Error('No final editions available');
  loadEdition(0);
  render();
  window.addEventListener('hashchange',render);
}).catch(err=>{
  console.error(err);
  main.innerHTML='<section class="loading"><h1>Edition unavailable.</h1><p>Run the crossword engine to generate the local puzzle set, then refresh this page using the local server.</p><a href="">Try again</a></section>';
});
