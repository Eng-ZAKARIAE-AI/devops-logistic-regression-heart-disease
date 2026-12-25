const form = document.querySelector('form');
const submit = form.querySelector('[type=submit]');
const output = document.querySelector('output');
const dialog = document.querySelector('dialog');
const motion = document.querySelector('#motion');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const initial = output.innerHTML;
let pending;

document.querySelector('#about').onclick = () => dialog.showModal();
document.querySelector('#close').onclick = () => dialog.close();

const petals = document.querySelector('.petals');
for (let i = 0; i < 72; i++) {
  const petal = document.createElement('span');
  petal.style.left = (i * 37 % 100) + '%';
  petal.style.setProperty('--top', (i * 53 % 100) + '%');
  petal.style.setProperty('--angle', (i * 71 % 360) + 'deg');
  const duration = 13 + i % 13;
  petal.style.setProperty('--duration', duration + 's');
  petal.style.setProperty('--delay', -(i * 53 % 100) * duration / 100 + 's');
  petals.append(petal);
}

const panel = document.querySelector('aside');
const cards = [form, panel];
const desktop = matchMedia('(min-width:921px) and (hover:hover) and (pointer:fine)');
function resetTilt(card) {
  for (const key of ['--rx','--ry','--x','--y']) card.style.removeProperty(key);
}
for (const card of cards) {
  card.onpointermove = event => {
    if (!desktop.matches || reduced.matches || document.body.classList.contains('paused')) return;
    const rect = card.getBoundingClientRect();
    const x = (event.clientX - rect.left) / rect.width;
    const y = (event.clientY - rect.top) / rect.height;
    card.style.setProperty('--rx', (0.5 - y) * 11 + 'deg');
    card.style.setProperty('--ry', (x - 0.5) * 12 + 'deg');
    card.style.setProperty('--x', x * 100 + '%');
    card.style.setProperty('--y', y * 100 + '%');
  };
  card.onpointerleave = () => resetTilt(card);
}

function setPaused(paused) {
  document.body.classList.toggle('paused', paused);
  cards.forEach(resetTilt);
  motion.setAttribute('aria-label', paused ? 'Activer les animations' : 'Suspendre les animations');
  motion.querySelector('path').setAttribute('d', paused ? 'M7 5l11 7-11 7z' : 'M8 5v14M16 5v14');
}
setPaused(reduced.matches);
reduced.onchange = () => setPaused(reduced.matches);
motion.onclick = () => setPaused(!document.body.classList.contains('paused'));

function busy(active) {
  submit.disabled = active;
  submit.querySelector('b').textContent = active ? 'Analyse en cours…' : 'Lancer la prédiction';
}
function clearPrediction() {
  pending?.abort();
  pending = null;
  busy(false);
  panel.classList.remove('low','high');
  output.innerHTML = initial;
}
form.oninput = form.onreset = clearPrediction;
form.onsubmit = async event => {
  event.preventDefault();
  clearPrediction();
  const request = pending = new AbortController();
  const timeout = setTimeout(() => request.abort(), 15000);
  const payload = Object.fromEntries([...new FormData(form)].map(([k,v]) => [k,v === '' ? null : Number(v)]));
  busy(true);
  output.textContent = 'Analyse en cours…';
  try {
    const response = await fetch('/predict', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify(payload), signal:request.signal
    });
    const data = await response.json();
    if (pending !== request) return;
    if (!response.ok) {
      output.textContent = data.error || 'Vérifiez les données saisies.';
    } else {
      const title = document.createElement('strong');
      title.textContent = 'Classe ' + data.prediction + ' · ' + data.label;
      const score = document.createElement('span');
      score.textContent = data.probability.toLocaleString('fr-FR',{style:'percent',minimumFractionDigits:1});
      const track = document.createElement('span');
      track.className = 'track';
      track.setAttribute('aria-hidden', 'true');
      track.style.setProperty('--score', data.probability);
      panel.classList.add(data.prediction === 1 ? 'high' : 'low');
      output.replaceChildren(title,'Score de la classe 1 · ',score,track,
        'Modèle ' + data.model_version.slice(0,12));
    }
  } catch {
    if (pending === request) output.textContent = 'Service indisponible. Réessayez.';
  } finally {
    clearTimeout(timeout);
    if (pending === request) {
      pending = null;
      busy(false);

      if (output.getBoundingClientRect().bottom > innerHeight) {
        output.scrollIntoView({block:'center',behavior:document.body.classList.contains('paused')?'instant':'smooth'});
      }
    }
  }
};
