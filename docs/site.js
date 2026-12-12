const select = selector => document.querySelector(selector);
const views = [[13,'Above the deck'],[12,'Telegraph Hill'],[11,'Fort Point'],[14,'Embarcadero'],[15,'North Beach'],[10,'Pacific skyline']];
const chapters = ['Golden Gate','Presidio','Golden Gate Park','Sunset','Twin Peaks','Southern districts','Bay Bridge','Embarcadero','North Beach','Pacific skyline'];
const screenImage = select('#view');
const video = select('video');
const cinema = select('#cinema');
const info = select('#info');
let active = 0;

function show(index) {
  active = (index + views.length) % views.length;
  const [camera, name] = views[active];
  screenImage.src = `${camera}.webp`;
  screenImage.alt = `Blender render of San Francisco — ${name}`;
  select('#place').textContent = name;
  select('#count').textContent = `0${active+1} / 06`;
  thumbnails.forEach((button, position) => button.setAttribute('aria-pressed', position === active));
}

const thumbnails = views.map(([camera,name], index) => {
  const button = document.createElement('button');
  button.innerHTML = `<img src="${camera}-small.webp" alt="${name}">`;
  button.onclick = () => show(index);
  select('#strip').append(button);
  return button;
});
show(0);
select('#prev').onclick = () => show(active-1);
select('#next').onclick = () => show(active+1);
document.addEventListener('keydown', event => {
  if (document.querySelector('dialog[open]')) return;
  if (event.key === 'ArrowRight') show(active+1);
  if (event.key === 'ArrowLeft') show(active-1);
});
for (const dialog of [cinema, info]) {
  dialog.querySelector('.close').onclick = () => dialog.close();
  dialog.onclick = event => {
    if (event.target === dialog && !dialog.matches(':hover')) dialog.close();
  };
}
select('#get').onclick = select('#about').onclick = () => info.showModal();
select('#play').onclick = () => {
  cinema.showModal();
  video.play().catch(() => video.focus());
};
cinema.onclose = () => video.pause();
const stops = chapters.map((name,index) => {
  const button = document.createElement('button');
  button.textContent = `00:${String(index*5).padStart(2,'0')}  ${name}`;
  button.onclick = () => {
    video.currentTime = index*5;
    video.play().catch(() => video.focus());
  };
  select('#chapters').append(button);
  return button;
});
video.ontimeupdate = () => {
  const current = stops[Math.min(9,Math.floor(video.currentTime/5))];
  if (current.getAttribute('aria-current') === 'true') return;
  stops.forEach(button => button.setAttribute('aria-current',button === current));
  if (cinema.open) current.scrollIntoView({block:'nearest',inline:'nearest'});
};

const download = select('#model');
download.onclick = async () => {
  download.disabled = true;
  const parts = [];
  try {
    const manifest = await (await fetch('model.json')).json();
    for (const [index, size] of manifest.entries()) {
      download.textContent = `Preparing scene · ${index+1} / ${manifest.length}`;
      const response = await fetch(`scene-${index}.bin`);
      const part = await response.blob();
      if (!response.ok || part.size !== size) throw new Error('Incomplete part');
      parts.push(part);
    }
    const anchor = document.createElement('a');
    anchor.href = URL.createObjectURL(new Blob(parts,{type:'application/octet-stream'}));
    anchor.download = 'San Francisco - Flight.blend';
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(anchor.href),60000);
    download.textContent = 'Download again';
  } catch {
    download.textContent = 'Download failed · Retry';
  } finally {
    download.disabled = false;
  }
};
