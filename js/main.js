const DATA_FILES={profile:"data/profile.json",education:"data/education.json",experience:"data/experience.json",projects:"data/projects.json",certifications:"data/certifications.json",skills:"data/skills.json",achievements:"data/achievements.json",documents:"data/documents.json"};
const state={profile:null,education:[],experience:[],projects:[],certifications:[],skills:[],achievements:[],documents:[],projectCategory:"All"};

const escapeHtml=(value="")=>String(value).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;").replaceAll("'","&#039;");
const safeUrl=(url="#")=>{const x=String(url).trim();return x.startsWith("javascript:")?"#":x;};
async function loadJson(path){const r=await fetch(path,{cache:"no-store"});if(!r.ok)throw new Error(`Could not load ${path}: ${r.status}`);return r.json();}
async function loadAllData(){for(const [key,path] of Object.entries(DATA_FILES))state[key]=await loadJson(path);}

function renderProfile(){
  const p=state.profile;
  document.title=`${p.name} | AI/ML Portfolio`;
  document.getElementById("aboutText").textContent=p.about;
  document.getElementById("quickProfile").innerHTML=p.quickProfile.map(x=>`<div><div class="small text-secondary text-uppercase fw-bold">${escapeHtml(x.label)}</div><div class="fw-semibold mt-1">${escapeHtml(x.value)}</div></div>`).join("");
  document.getElementById("statsRow").innerHTML=p.stats.map(x=>`<div class="col-6 col-lg-3"><div class="stat-card"><div class="stat-value">${escapeHtml(x.value)}</div><div class="stat-label">${escapeHtml(x.label)}</div></div></div>`).join("");
  document.getElementById("socialLinks").innerHTML=p.social.map(x=>`<a href="${safeUrl(x.url)}" target="_blank" rel="noopener noreferrer"><i class="bi ${escapeHtml(x.icon)}"></i><span>${escapeHtml(x.label)}</span></a>`).join("");
  document.getElementById("contactLinks").innerHTML=p.social.map(x=>`<a class="btn btn-light text-dark rounded-pill text-start" href="${safeUrl(x.url)}" target="_blank" rel="noopener noreferrer"><i class="bi ${escapeHtml(x.icon)} me-2"></i>${escapeHtml(x.label)}</a>`).join("");
  document.getElementById("footerYear").textContent=new Date().getFullYear();
}
function renderEducation(){
  document.getElementById("educationTimeline").innerHTML=state.education.map(x=>`<article class="timeline-item reveal"><div class="timeline-dot"></div><div class="timeline-card"><div class="d-flex flex-column flex-md-row justify-content-between gap-2"><div><div class="section-kicker">${escapeHtml(x.period)}</div><h3 class="h4 mt-2 mb-1">${escapeHtml(x.degree)}</h3><div class="fw-semibold">${escapeHtml(x.institution)}</div></div><div class="text-secondary small">${escapeHtml(x.location)}</div></div><p class="text-secondary mt-3 mb-3">${escapeHtml(x.description)}</p><div class="d-flex flex-wrap gap-2">${x.highlights.map(y=>`<span class="tag">${escapeHtml(y)}</span>`).join("")}</div></div></article>`).join("");
}
function renderExperience(){
  document.getElementById("experienceList").innerHTML=state.experience.map(x=>`<div class="col-lg-6"><article class="experience-card reveal"><div class="experience-body"><div class="d-flex justify-content-between gap-3"><div><div class="section-kicker">${escapeHtml(x.period)}</div><h3 class="h5 mt-2 mb-1">${escapeHtml(x.role)}</h3><div class="fw-semibold">${escapeHtml(x.organization)}</div></div><i class="bi bi-briefcase fs-4 text-primary"></i></div><p class="text-secondary mt-3 mb-3">${escapeHtml(x.description)}</p><div class="d-flex flex-wrap gap-2">${x.tags.map(y=>`<span class="tag">${escapeHtml(y)}</span>`).join("")}</div></div></article></div>`).join("");
}
function renderProjectFilters(){
  const cats=["All",...new Set(state.projects.map(x=>x.category))];
  document.getElementById("projectFilters").innerHTML=cats.map(x=>`<button class="btn btn-sm rounded-pill ${state.projectCategory===x?"btn-primary":"btn-outline-secondary"} project-filter" data-category="${escapeHtml(x)}">${escapeHtml(x)}</button>`).join("");
  document.querySelectorAll(".project-filter").forEach(b=>b.addEventListener("click",()=>{state.projectCategory=b.dataset.category;renderProjectFilters();renderProjects();}));
}
function renderProjects(){
  const arr=state.projectCategory==="All"?state.projects:state.projects.filter(x=>x.category===state.projectCategory);
  document.getElementById("projectsGrid").innerHTML=arr.map(x=>`<div class="col-md-6 col-xl-4"><article class="project-card reveal"><img class="project-image" src="${safeUrl(x.image)}" alt="${escapeHtml(x.name)} project illustration" loading="lazy"><div class="project-body"><div class="d-flex justify-content-between align-items-start gap-2"><span class="tag">${escapeHtml(x.category)}</span><span class="small text-primary fw-bold">${escapeHtml(x.metric)}</span></div><h3 class="h5 mt-3 mb-2">${escapeHtml(x.name)}</h3><p class="text-secondary">${escapeHtml(x.description)}</p><div class="d-flex flex-wrap gap-2 mb-4">${x.stack.map(y=>`<span class="tag">${escapeHtml(y)}</span>`).join("")}</div><div class="project-links">${x.github&&x.github!=="#" ? `<a class="btn btn-sm btn-outline-secondary rounded-pill" href="${safeUrl(x.github)}" target="_blank" rel="noopener"><i class="bi bi-github me-1"></i>GitHub</a>`:""}${x.demo&&x.demo!=="#" ? `<a class="btn btn-sm btn-primary rounded-pill" href="${safeUrl(x.demo)}" target="_blank" rel="noopener"><i class="bi bi-box-arrow-up-right me-1"></i>Demo</a>`:""}</div></div></article></div>`).join("");
  revealElements();
}
function renderCertCategories(){
  const cats=[...new Set(state.certifications.map(x=>x.category))].sort();
  document.getElementById("certCategory").innerHTML=`<option value="all">All categories</option>`+cats.map(x=>`<option value="${escapeHtml(x)}">${escapeHtml(x)}</option>`).join("");
}
function renderCertifications(){
  const q=document.getElementById("certSearch").value.trim().toLowerCase(),cat=document.getElementById("certCategory").value;
  const arr=state.certifications.filter(x=>{const h=`${x.name} ${x.provider} ${x.category} ${x.description} ${x.skills.join(" ")}`.toLowerCase();return(!q||h.includes(q))&&(cat==="all"||x.category===cat)});
  document.getElementById("certificationsGrid").innerHTML=arr.map(x=>`<div class="col-md-6 col-xl-4"><article class="cert-card reveal"><div class="cert-image-wrap"><img class="cert-image" src="${safeUrl(x.thumbnail)}" alt="${escapeHtml(x.name)} certificate preview" loading="lazy"></div><div class="cert-body"><div class="d-flex justify-content-between align-items-start gap-2"><span class="tag">${escapeHtml(x.category)}</span><span class="small text-secondary">${escapeHtml(x.year)}</span></div><h3 class="h5 mt-3 mb-1">${escapeHtml(x.name)}</h3><div class="fw-semibold">${escapeHtml(x.provider)}</div><p class="text-secondary small mt-2">${escapeHtml(x.description)}</p><div class="d-flex flex-wrap gap-2 mb-3">${x.skills.map(y=>`<span class="tag">${escapeHtml(y)}</span>`).join("")}</div><button class="btn btn-primary btn-sm rounded-pill view-document" data-title="${escapeHtml(x.name)}" data-subtitle="${escapeHtml(x.provider)} · ${escapeHtml(x.year)}" data-file="${safeUrl(x.certificate)}" data-type="pdf"><i class="bi bi-eye me-1"></i>View Certificate</button></div></article></div>`).join("");
  document.getElementById("certEmpty").classList.toggle("d-none",arr.length>0);bindDocumentButtons();revealElements();
}
function renderSkills(){
  document.getElementById("skillsGrid").innerHTML=state.skills.map(x=>`<div class="col-md-6 col-xl-4"><article class="skill-card reveal"><div class="skill-icon"><i class="bi ${escapeHtml(x.icon)}"></i></div><h3 class="h5 mt-3">${escapeHtml(x.name)}</h3><div class="d-flex flex-wrap gap-2 mt-3">${x.skills.map(y=>`<span class="tag">${escapeHtml(y)}</span>`).join("")}</div></article></div>`).join("");
}
function renderAchievements(){
  document.getElementById("achievementsGrid").innerHTML=state.achievements.map(x=>`<div class="col-md-6 col-lg-3"><article class="achievement-card reveal"><div class="achievement-body"><div class="achievement-icon"><i class="bi ${escapeHtml(x.icon)}"></i></div><div class="section-kicker mt-4">${escapeHtml(x.detail)}</div><h3 class="h5 mt-2">${escapeHtml(x.title)}</h3><p class="text-secondary mb-0">${escapeHtml(x.description)}</p></div></article></div>`).join("");
}
function renderDocuments(){
  document.getElementById("documentsGrid").innerHTML=state.documents.map(x=>`<div class="col-md-6"><article class="document-card reveal"><div class="d-flex align-items-start gap-3"><div class="document-icon"><i class="bi ${x.type==="image"?"bi-image":"bi-file-earmark-pdf"}"></i></div><div class="flex-grow-1"><div class="section-kicker">${escapeHtml(x.category)}</div><h3 class="h5 mt-2 mb-1">${escapeHtml(x.title)}</h3><p class="text-secondary small mb-3">${escapeHtml(x.description)}</p><div class="document-actions"><button class="btn btn-sm btn-primary rounded-pill view-document" data-title="${escapeHtml(x.title)}" data-subtitle="${escapeHtml(x.category)}" data-file="${safeUrl(x.file)}" data-type="${escapeHtml(x.type)}"><i class="bi bi-eye me-1"></i>Preview</button><a class="btn btn-sm btn-outline-secondary rounded-pill" href="${safeUrl(x.file)}" download="${escapeHtml(x.downloadName||"")}"><i class="bi bi-download me-1"></i>Download</a></div></div></div></article></div>`).join("");
  bindDocumentButtons();revealElements();
}
function bindDocumentButtons(){document.querySelectorAll(".view-document").forEach(b=>b.addEventListener("click",()=>openDocumentViewer(b.dataset)))}
function openDocumentViewer({title,subtitle,file,type}){
  const modal=bootstrap.Modal.getOrCreateInstance(document.getElementById("documentModal"));
  document.getElementById("documentModalTitle").textContent=title;
  document.getElementById("documentModalSubtitle").textContent=subtitle;
  document.getElementById("documentViewer").innerHTML=`<div class="spinner-border text-primary" role="status" aria-label="Loading"></div>`;
  document.getElementById("documentOpenLink").href=file;
  document.getElementById("documentDownloadLink").href=file;
  setTimeout(()=>{document.getElementById("documentViewer").innerHTML=type==="image"?`<img src="${safeUrl(file)}" alt="${escapeHtml(title)}">`:`<iframe src="${safeUrl(file)}#toolbar=1&navpanes=0" title="${escapeHtml(title)}"></iframe>`},100);
  modal.show();
}
function setupSearchAndFilters(){document.getElementById("certSearch").addEventListener("input",renderCertifications);document.getElementById("certCategory").addEventListener("change",renderCertifications)}
function setupTheme(){
  const toggle=document.getElementById("themeToggle"),stored=localStorage.getItem("portfolio-theme"),preferred=stored||(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light");
  applyTheme(preferred);toggle.addEventListener("click",()=>applyTheme(document.documentElement.dataset.theme==="dark"?"light":"dark"));
}
function applyTheme(theme){document.documentElement.dataset.theme=theme;localStorage.setItem("portfolio-theme",theme);document.getElementById("themeToggle").innerHTML=theme==="dark"?'<i class="bi bi-sun-fill"></i>':'<i class="bi bi-moon-stars-fill"></i>'}
function setupScrollProgress(){
  const p=document.getElementById("scroll-progress"),u=()=>{const top=scrollY,h=document.documentElement.scrollHeight-innerHeight;p.style.width=`${h>0?(top/h)*100:0}%`};
  addEventListener("scroll",u,{passive:true});u();
}
function setupNavCollapse(){document.querySelectorAll("#mainNav .nav-link").forEach(l=>l.addEventListener("click",()=>{const m=document.getElementById("mainNav"),c=bootstrap.Collapse.getInstance(m);if(c)c.hide()}))}
function revealElements(){
  const els=document.querySelectorAll(".reveal:not(.observer-bound)");
  if(!("IntersectionObserver" in window)){els.forEach(x=>x.classList.add("show"));return}
  const ob=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add("show");ob.unobserve(e.target)}}),{threshold:.08});
  els.forEach(e=>{e.classList.add("observer-bound");ob.observe(e)});
}
function showFatalError(e){console.error(e);document.body.insertAdjacentHTML("afterbegin",'<div class="alert alert-danger rounded-0 mb-0 text-center">Portfolio data could not be loaded. Check the browser console and file paths.</div>')}
async function init(){try{setupTheme();setupScrollProgress();await loadAllData();renderProfile();renderEducation();renderExperience();renderProjectFilters();renderProjects();renderCertCategories();renderCertifications();renderSkills();renderAchievements();renderDocuments();setupSearchAndFilters();setupNavCollapse();revealElements()}catch(e){showFatalError(e)}}
document.addEventListener("DOMContentLoaded",init);
