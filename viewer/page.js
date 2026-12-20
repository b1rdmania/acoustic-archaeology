const header = document.querySelector('header');
const cameras = [...document.querySelectorAll('[data-view]')];
const stage = document.querySelector('#stage');
const movie = document.querySelector('video');

const paper = document.querySelector('#paper');
const film = document.querySelector('#video');
const tabs = document.querySelectorAll('header nav a');
function navigate() {
  const watching = location.hash === '#video';
  paper.hidden = watching;
  film.hidden = !watching;
  if (watching) viewer?.stop();
  else movie.pause();
  for (const tab of tabs) {
    if (tab.hash === (watching ? '#video' : '#paper')) tab.setAttribute('aria-current','page');
    else tab.removeAttribute('aria-current');
  }
  if (watching || location.hash === '#paper') window.scrollTo(0,0);
  followCameraLink();
}
new ResizeObserver(() => {
  document.documentElement.style.setProperty('--header', header.offsetHeight + 'px');
}).observe(header);

let view = 'perspective';
let visible = false;
let viewer;
function setCamera(next) {
  view = next;
  cameras.forEach(button => button.setAttribute('aria-pressed', button.dataset.view === view));
  if (visible && !paper.hidden) viewer?.show(view);
}
function followCameraLink() {
  const camera = cameras.find(button => '#' + button.dataset.view === location.hash);
  if (camera) {
    setCamera(camera.dataset.view);
    document.querySelector('#model').scrollIntoView();
  }
}
cameras.forEach(button => button.onclick = () => {
  setCamera(button.dataset.view);
  history.replaceState(null, '', '#' + view);
});
document.querySelectorAll("a[href]").forEach(link => {
  link.addEventListener("click", () => { if (link.hash === location.hash) followCameraLink(); });
});
addEventListener('hashchange', navigate);
navigate();
document.querySelectorAll('[data-zoom]').forEach(button => {
  button.onclick = () => viewer?.zoom(button.dataset.zoom);
});

new IntersectionObserver(([entry]) => {
  visible = entry.isIntersecting;
  if (visible && !paper.hidden) viewer?.show(view);
  else viewer?.stop();
}).observe(stage);
try {
  viewer = await import('./app.js?v=8');
  if (visible && !paper.hidden) viewer.show(view);
} catch (error) {
  console.error(error);
  document.querySelector('main').innerHTML = '<p class="error">The interactive model could not load. <a href="#layout">Open the original speaker plan ↓</a></p>';
  cameras.forEach(button => button.disabled = true);
}
