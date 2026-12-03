const DATA_FILES = {
  profile: "data/profile.json",
  education: "data/education.json",
  minors: "data/minors.json",
  experience: "data/experience.json",
  projects: "data/projects.json",
  certifications: "data/certifications.json",
  workshops: "data/workshops.json",
  skills: "data/skills.json",
  achievements: "data/achievements.json",
  documents: "data/documents.json"
};

const state = {
  profile: null,
  education: [],
  minors: [],
  experience: [],
  projects: [],
  certifications: [],
  workshops: [],
  skills: [],
  achievements: [],
  documents: [],
  projectCategory: "All"
};

const escapeHtml = (value = "") =>
  String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");

const safeUrl = (url = "#") => {
  const x = String(url).trim();
  return x.startsWith("javascript:") ? "#" : x;
};

async function loadJson(path) {
  const response = await fetch(path, { cache: "no-store" });

  if (!response.ok) {
    throw new Error(`Could not load ${path}: ${response.status}`);
  }

  return response.json();
}

async function loadAllData() {
  for (const [key, path] of Object.entries(DATA_FILES)) {
    state[key] = await loadJson(path);
  }
}


/* =========================================================
   PROFILE IMAGE ROTATION
========================================================= */

function renderRandomHeroImage(profile) {
  const imageElement = document.getElementById("heroProfileImage");

  if (!imageElement) {
    return;
  }

  // Keep the HTML image as a fallback, while allowing multiple
  // image paths to be configured in data/profile.json.
  const fallbackImage = imageElement.getAttribute("src");
  const configuredImages = Array.isArray(profile.heroImages)
    ? profile.heroImages.filter(
        imagePath => typeof imagePath === "string" && imagePath.trim()
      )
    : [];

  const images = [...new Set(
    (configuredImages.length ? configuredImages : [fallbackImage])
      .filter(Boolean)
      .map(imagePath => imagePath.trim())
  )];

  if (!images.length) {
    return;
  }

  const storageKey = "portfolio-last-hero-image";
  let previousImage = null;
  let selectedImage;

  try {
    previousImage = localStorage.getItem(storageKey);
  } catch (error) {
    // Storage may be unavailable in restrictive browser settings.
  }

  // Avoid showing the same image twice in a row when at least two
  // different images are configured.
  const candidates = images.length > 1
    ? images.filter(imagePath => imagePath !== previousImage)
    : images;

  const selectionPool = candidates.length ? candidates : images;
  selectedImage = selectionPool[
    Math.floor(Math.random() * selectionPool.length)
  ];

  imageElement.src = safeUrl(selectedImage);

  try {
    localStorage.setItem(storageKey, selectedImage);
  } catch (error) {
    // The image still works when localStorage is unavailable.
  }
}


/* =========================================================
   PROFILE
========================================================= */

function renderProfile() {
  const profile = state.profile;

  document.title = `${profile.name} | ${profile.title || "AI/ML Portfolio"}`;

  renderRandomHeroImage(profile);

  document.getElementById("aboutText").textContent = profile.about;

  document.getElementById("quickProfile").innerHTML =
    profile.quickProfile
      .map(
        item => `
          <div>
            <div class="small text-secondary text-uppercase fw-bold">
              ${escapeHtml(item.label)}
            </div>

            <div class="fw-semibold mt-1">
              ${escapeHtml(item.value)}
            </div>
          </div>
        `
      )
      .join("");

  document.getElementById("statsRow").innerHTML =
    profile.stats
      .map(
        stat => `
          <div class="col-6 col-md-4 col-xl">
            <div class="stat-card">
              <div class="stat-value">
                ${escapeHtml(stat.value)}
              </div>

              <div class="stat-label">
                ${escapeHtml(stat.label)}
              </div>
            </div>
          </div>
        `
      )
      .join("");

  document.getElementById("socialLinks").innerHTML =
    profile.social
      .map(
        link => `
          <a
            href="${safeUrl(link.url)}"
            target="_blank"
            rel="noopener noreferrer"
          >
            <i class="bi ${escapeHtml(link.icon)}"></i>
            <span>${escapeHtml(link.label)}</span>
          </a>
        `
      )
      .join("");

  document.getElementById("contactLinks").innerHTML =
    profile.social
      .map(
        link => `
          <a
            class="btn btn-light text-dark rounded-pill text-start"
            href="${safeUrl(link.url)}"
            target="_blank"
            rel="noopener noreferrer"
          >
            <i class="bi ${escapeHtml(link.icon)} me-2"></i>
            ${escapeHtml(link.label)}
          </a>
        `
      )
      .join("");

  document.getElementById("footerYear").textContent =
    new Date().getFullYear();
}


/* =========================================================
   EDUCATION
========================================================= */

function renderEducation() {
  document.getElementById("educationTimeline").innerHTML =
    state.education
      .map(
        item => `
          <article class="timeline-item reveal">

            <div class="timeline-dot"></div>

            <div class="timeline-card">

              <div
                class="d-flex flex-column flex-md-row justify-content-between gap-2"
              >

                <div>

                  <div class="section-kicker">
                    ${escapeHtml(item.period)}
                  </div>

                  <h3 class="h4 mt-2 mb-1">
                    ${escapeHtml(item.degree)}
                  </h3>

                  <div class="fw-semibold">
                    ${escapeHtml(item.institution)}
                  </div>

                </div>

                <div class="text-secondary small">
                  ${escapeHtml(item.location)}
                </div>

              </div>

              <p class="text-secondary mt-3 mb-3">
                ${escapeHtml(item.description)}
              </p>

              <div class="d-flex flex-wrap gap-2">
                ${item.highlights
                  .map(
                    highlight => `
                      <span class="tag">
                        ${escapeHtml(highlight)}
                      </span>
                    `
                  )
                  .join("")}
              </div>

            </div>
          </article>
        `
      )
      .join("");
}


/* =========================================================
   ACADEMIC MINORS
========================================================= */

function renderMinors() {
  const minorsGrid =
    document.getElementById("minorsGrid");

  if (!minorsGrid) {
    return;
  }

  const minors =
    state.minors || [];

  minorsGrid.innerHTML =
    minors
      .map(minor => {

        const skills =
          minor.skills || [];

        const courses =
          minor.courses || [];

        return `
          <div class="col-md-6">

            <article class="minor-card reveal">

              <!-- Header -->
              <div
                class="minor-header d-flex align-items-center justify-content-between"
              >

                <div>

                  <div class="eyebrow mb-2">
                    ACADEMIC MINOR
                  </div>

                  <h3 class="h4 mb-1">
                    ${escapeHtml(minor.name)}
                  </h3>

                  <div class="fw-semibold">
                    ${escapeHtml(minor.provider)}
                  </div>

                </div>

                ${
                  minor.year
                    ? `
                      <div class="minor-year">
                        ${escapeHtml(minor.year)}
                      </div>
                    `
                    : ""
                }

              </div>

              <!-- Body -->
              <div class="minor-body">

                <p class="text-secondary mb-4">
                  ${escapeHtml(minor.description)}
                </p>

                <!-- Courses -->
                ${
                  courses.length
                    ? `
                      <div class="mb-4">

                        <div class="small text-secondary fw-semibold mb-2">
                          COURSES COMPLETED
                        </div>

                        <div class="minor-courses">

                          ${courses
                            .map(
                              course => `
                                <div class="minor-course">

                                  <span class="minor-course-code">
                                    ${escapeHtml(course.code)}
                                  </span>

                                  <span>
                                    ${escapeHtml(course.name)}
                                  </span>

                                </div>
                              `
                            )
                            .join("")}

                        </div>

                      </div>
                    `
                    : ""
                }

                <!-- Skills -->
                ${
                  skills.length
                    ? `
                      <div class="d-flex flex-wrap gap-2 mb-4">

                        ${skills
                          .map(
                            skill => `
                              <span class="tag">
                                ${escapeHtml(skill)}
                              </span>
                            `
                          )
                          .join("")}

                      </div>
                    `
                    : ""
                }

                <!-- Date -->
                ${
                  minor.date
                    ? `
                      <div class="small text-secondary mb-3">

                        <i class="bi bi-calendar3 me-1"></i>

                        Earned:
                        ${escapeHtml(minor.date)}

                      </div>
                    `
                    : ""
                }

                <!-- Certificate -->
                ${
                  minor.previewPages && minor.previewPages.length
                    ? `
                      <button
                        type="button"
                        class="btn btn-primary rounded-pill view-minor-certificate"
                        data-title="${escapeHtml(minor.name)}"
                        data-provider="${escapeHtml(minor.provider)}"
                        data-preview-pages="${escapeHtml(JSON.stringify(minor.previewPages || []))}"
                        data-type="pdf"
                      >

                        <i class="bi bi-eye me-1"></i>
                        View Certificate

                      </button>
                    `
                    : ""
                }

              </div>

            </article>

          </div>
        `;
      })
      .join("");

  bindMinorCertificateButtons();

  revealElements();
}


/* =========================================================
   MINOR CERTIFICATE VIEWER
========================================================= */

function bindMinorCertificateButtons() {
  document
    .querySelectorAll(".view-minor-certificate")
    .forEach(button => {

      button.addEventListener("click", () => {

        openDocumentViewer({
          title: button.dataset.title,
          subtitle: button.dataset.provider,
          previewPages: button.dataset.previewPages,
          type: button.dataset.type
        });

      });

    });
}


/* =========================================================
   EXPERIENCE
========================================================= */

function renderExperience() {
  document.getElementById("experienceList").innerHTML =
    state.experience
      .map(
        item => `
          <div class="col-lg-6">

            <article class="experience-card reveal">

              <div class="experience-body">

                <div
                  class="d-flex justify-content-between gap-3"
                >

                  <div>

                    <div class="section-kicker">
                      ${escapeHtml(item.period)}
                    </div>

                    <h3 class="h5 mt-2 mb-1">
                      ${escapeHtml(item.role)}
                    </h3>

                    <div class="fw-semibold">
                      ${escapeHtml(item.organization)}
                    </div>

                  </div>

                  <i class="bi bi-briefcase fs-4 text-primary"></i>

                </div>

                <p class="text-secondary mt-3 mb-3">
                  ${escapeHtml(item.description)}
                </p>

                <div class="d-flex flex-wrap gap-2 mb-3">
                  ${item.tags
                    .map(
                      tag => `
                        <span class="tag">
                          ${escapeHtml(tag)}
                        </span>
                      `
                    )
                    .join("")}
                </div>

                ${
                  item.documents &&
                  item.documents.some(
                    document => Array.isArray(document.previewPages) && document.previewPages.length > 0
                  )
                    ? `
                      <div class="mt-4">

                        <div class="small fw-semibold text-secondary mb-2">
                          Supporting Certificates
                        </div>

                        <div class="d-flex flex-wrap gap-2">

                          ${item.documents
                            .filter(
                              document => Array.isArray(document.previewPages) && document.previewPages.length > 0
                            )
                            .map(
                              document => `
                                <button
                                  type="button"
                                  class="btn btn-sm btn-outline-primary rounded-pill view-experience-document"
                                  data-title="${escapeHtml(document.title)}"
                                  data-subtitle="${escapeHtml(document.period || "")}"
                                  data-preview-pages="${escapeHtml(JSON.stringify(document.previewPages || []))}"
                                  data-type="${escapeHtml(
                                    document.type || "pdf"
                                  )}"
                                >
                                  <i class="bi bi-file-earmark-text me-1"></i>
                                  ${
                                    document.buttonLabel
                                      ? escapeHtml(document.buttonLabel)
                                      : item.documents.length === 1
                                        ? "View Supporting Certificate"
                                        : escapeHtml(document.period || "View Certificate")
                                  }
                                </button>
                              `
                            )
                            .join("")}

                        </div>

                      </div>
                    `
                    : ""
                }

              </div>

            </article>

          </div>
        `
      )
      .join("");

  bindExperienceDocumentButtons();

  revealElements();
}

/* =========================================================
   EXPERIENCE HANDLER BUTTON
========================================================= */

function bindExperienceDocumentButtons() {
  document
    .querySelectorAll(".view-experience-document")
    .forEach(button => {

      button.addEventListener("click", () => {

        openDocumentViewer({
          title: button.dataset.title,
          subtitle: button.dataset.subtitle,
          previewPages: button.dataset.previewPages,
          type: button.dataset.type
        });

      });

    });
}


/* =========================================================
   PROJECT FILTERS
========================================================= */

function renderProjectFilters() {
  const categories = [
    "All",
    ...new Set(state.projects.map(project => project.category))
  ];

  document.getElementById("projectFilters").innerHTML =
    categories
      .map(
        category => `
          <button
            class="btn btn-sm rounded-pill ${
              state.projectCategory === category
                ? "btn-primary"
                : "btn-outline-secondary"
            } project-filter"
            data-category="${escapeHtml(category)}"
          >
            ${escapeHtml(category)}
          </button>
        `
      )
      .join("");

  document.querySelectorAll(".project-filter").forEach(button => {
    button.addEventListener("click", () => {
      state.projectCategory = button.dataset.category;

      renderProjectFilters();
      renderProjects();
    });
  });
}


/* =========================================================
   PROJECTS
========================================================= */

function renderProjects() {
  const projects =
    state.projectCategory === "All"
      ? state.projects
      : state.projects.filter(
          project => project.category === state.projectCategory
        );

  document.getElementById("projectsGrid").innerHTML =
    projects
      .map(
        project => `
          <div class="col-md-6 col-xl-4">

            <article class="project-card reveal">

              <img
                class="project-image"
                src="${safeUrl(project.image)}"
                alt="${escapeHtml(project.name)} project illustration"
                loading="lazy"
              >

              <div class="project-body">

                <div
                  class="d-flex justify-content-between align-items-start gap-2"
                >

                  <span class="tag">
                    ${escapeHtml(project.category)}
                  </span>

                  <span class="small text-primary fw-bold">
                    ${escapeHtml(project.metric)}
                  </span>

                </div>

                <h3 class="h5 mt-3 mb-2">
                  ${escapeHtml(project.name)}
                </h3>

                <p class="text-secondary">
                  ${escapeHtml(project.description)}
                </p>

                <div class="d-flex flex-wrap gap-2 mb-4">
                  ${project.stack
                    .map(
                      technology => `
                        <span class="tag">
                          ${escapeHtml(technology)}
                        </span>
                      `
                    )
                    .join("")}
                </div>

                <div class="project-links">

                  ${
                    project.github && project.github !== "#"
                      ? `
                        <a
                          class="btn btn-sm btn-outline-secondary rounded-pill"
                          href="${safeUrl(project.github)}"
                          target="_blank"
                          rel="noopener"
                        >
                          <i class="bi bi-github me-1"></i>
                          GitHub
                        </a>
                      `
                      : ""
                  }

                  ${
                    project.demo && project.demo !== "#"
                      ? `
                        <a
                          class="btn btn-sm btn-primary rounded-pill"
                          href="${safeUrl(project.demo)}"
                          target="_blank"
                          rel="noopener"
                        >
                          <i class="bi bi-box-arrow-up-right me-1"></i>
                          Demo
                        </a>
                      `
                      : ""
                  }

                </div>

              </div>

            </article>

          </div>
        `
      )
      .join("");

  revealElements();
}


/* =========================================================
   CERTIFICATION CATEGORIES
========================================================= */

function renderCertCategories() {
  const categories = [
    ...new Set(
      state.certifications.map(certification => certification.category)
    )
  ].sort();

  document.getElementById("certCategory").innerHTML =
    `
      <option value="all">
        All categories
      </option>
    ` +
    categories
      .map(
        category => `
          <option value="${escapeHtml(category)}">
            ${escapeHtml(category)}
          </option>
        `
      )
      .join("");
}


/* =========================================================
   CERTIFICATION CARDS
========================================================= */

function renderCertifications() {
  const searchQuery = document
    .getElementById("certSearch")
    .value
    .trim()
    .toLowerCase();

  const selectedCategory =
    document.getElementById("certCategory").value;

  const filteredCertifications =
    state.certifications.filter(certification => {
      const searchableText = `
        ${certification.name}
        ${certification.provider}
        ${certification.category}
        ${certification.description}
        ${(certification.skills || []).join(" ")}
        ${certification.certificateId || ""}
        ${certification.verificationId || ""}
        ${certification.distinction || ""}
      `.toLowerCase();

      const matchesSearch =
        !searchQuery ||
        searchableText.includes(searchQuery);

      const matchesCategory =
        selectedCategory === "all" ||
        certification.category === selectedCategory;

      return matchesSearch && matchesCategory;
    });

  const certificationsGrid =
    document.getElementById("certificationsGrid");

  certificationsGrid.innerHTML =
    filteredCertifications
      .map(certification => {

        const skills =
          certification.skills || [];

        /*
          Determine the credential label.

          Older NPTEL records can continue using:
          certificateId

          Coursera records use:
          verificationId
        */
        const credentialId =
          certification.verificationId ||
          certification.certificateId ||
          "";

        const credentialLabel =
          certification.verificationId
            ? "Credential Verification"
            : "Certificate ID";

        /*
          Determine the credential header.

          Coursera certificates:
          COURSE CERTIFICATE

          Other certificates:
          NPTEL CERTIFICATION
          or certificateType if provided.
        */
        const credentialHeader =
          certification.certificateType ||
          (
            certification.verificationUrl
              ? "COURSE CERTIFICATE"
              : "NPTEL CERTIFICATION"
          );

        const credentialSubheader =
          certification.verificationUrl
            ? "Verified Credential"
            : "Professional Credential";

        return `
          <div class="col-md-6 col-xl-4">

            <article class="cert-card reveal">

              <!-- Credential header -->
              <div
                class="cert-image-wrap d-flex align-items-center justify-content-center"
              >

                <div class="text-center">

                  <div class="mb-2">
                    <i
                      class="bi bi-award-fill text-primary"
                      style="font-size: 3.5rem;"
                    ></i>
                  </div>

                  <div class="fw-bold">
                    ${escapeHtml(credentialHeader)}
                  </div>

                  <div class="small text-secondary mt-1">
                    ${escapeHtml(credentialSubheader)}
                  </div>

                </div>

              </div>

              <!-- Certificate information -->
              <div class="cert-body">

                <!-- Category + Year -->
                <div
                  class="d-flex justify-content-between align-items-start gap-2"
                >

                  <span class="tag">
                    ${escapeHtml(certification.category)}
                  </span>

                  <span class="small text-secondary">
                    ${escapeHtml(certification.year)}
                  </span>

                </div>

                <!-- Certificate title -->
                <h3 class="h5 mt-3 mb-1">
                  ${escapeHtml(certification.name)}
                </h3>

                <!-- Issuing organization -->
                <div class="fw-semibold">
                  ${escapeHtml(certification.provider)}
                </div>

                <!-- Description -->
                <p class="text-secondary small mt-2 mb-3">
                  ${escapeHtml(certification.description)}
                </p>

                <!-- Skills -->
                <div class="d-flex flex-wrap gap-2 mb-3">

                  ${skills
                    .map(
                      skill => `
                        <span class="tag">
                          ${escapeHtml(skill)}
                        </span>
                      `
                    )
                    .join("")}

                </div>

                <!-- Distinction -->
                ${
                  certification.distinction
                    ? `
                      <div class="mb-3">

                        <span
                          class="badge rounded-pill text-bg-warning"
                        >
                          <i class="bi bi-trophy-fill me-1"></i>
                          ${escapeHtml(
                            certification.distinction
                          )}
                        </span>

                      </div>
                    `
                    : ""
                }

                <!-- Credential Verification / Certificate ID -->
                ${
                  credentialId
                    ? `
                      <div
                        class="mt-3 p-3 rounded-3"
                        style="
                          background: var(--surface-2);
                          border: 1px solid var(--border);
                        "
                      >

                        <div
                          class="small text-secondary fw-semibold mb-1"
                        >
                          ${escapeHtml(credentialLabel)}
                        </div>

                        <div
                          class="d-flex align-items-center justify-content-between gap-2"
                        >

                          <code
                            class="small text-break"
                            style="
                              color: var(--text);
                              word-break: break-all;
                            "
                          >
                            ${escapeHtml(credentialId)}
                          </code>

                          <button
                            type="button"
                            class="btn btn-sm btn-outline-secondary rounded-pill copy-cert-id flex-shrink-0"
                            data-certificate-id="${escapeHtml(
                              credentialId
                            )}"
                            title="Copy verification ID"
                            aria-label="Copy verification ID"
                          >
                            <i class="bi bi-copy"></i>
                          </button>

                        </div>

                      </div>
                    `
                    : ""
                }

                <!-- Certification actions -->
                ${
                  (certification.previewPages && certification.previewPages.length) ||
                  certification.verificationUrl
                    ? `
                      <div
                        class="d-flex flex-wrap gap-2 mt-3"
                      >

                        ${
                          certification.previewPages && certification.previewPages.length
                            ? `
                              <button
                                type="button"
                                class="btn btn-sm btn-primary rounded-pill view-certificate"
                                data-title="${escapeHtml(
                                  certification.name
                                )}"
                                data-provider="${escapeHtml(
                                  certification.provider
                                )}"
                                data-preview-pages="${escapeHtml(JSON.stringify(certification.previewPages || []))}"
                                title="View certificate"
                              >
                                <i class="bi bi-eye me-1"></i>
                                View Certificate
                              </button>
                            `
                            : ""
                        }

                        ${
                          certification.verificationUrl
                            ? `
                              <a
                                href="${safeUrl(
                                  certification.verificationUrl
                                )}"
                                target="_blank"
                                rel="noopener noreferrer"
                                class="btn btn-sm btn-outline-primary rounded-pill"
                                title="Verify this credential on Coursera"
                              >
                                <i class="bi bi-patch-check me-1"></i>
                                Verify Credential
                                <i
                                  class="bi bi-box-arrow-up-right ms-1"
                                ></i>
                              </a>
                            `
                            : ""
                        }

                      </div>
                    `
                    : ""
                }

              </div>

            </article>

          </div>
        `;
      })
      .join("");

  document
    .getElementById("certEmpty")
    .classList.toggle(
      "d-none",
      filteredCertifications.length > 0
    );

  // Bind copy buttons for certificate / verification IDs
  bindCertificateCopyButtons();

  // Bind certificate viewer buttons
  bindCertificateViewButtons();

  // Trigger scroll reveal animation
  revealElements();
}


function bindCertificateViewButtons() {
  document
    .querySelectorAll(".view-certificate")
    .forEach(button => {
      button.addEventListener("click", () => {
        openDocumentViewer({
          title: button.dataset.title,
          subtitle: button.dataset.provider,
          previewPages: button.dataset.previewPages,
          type: "pdf"
        });
      });
    });
}




/* =========================================================
   COPY CERTIFICATE ID
========================================================= */

function bindCertificateCopyButtons() {
  document
    .querySelectorAll(".copy-cert-id")
    .forEach(button => {

      button.addEventListener("click", async () => {

        const certificateId =
          button.dataset.certificateId;

        try {

          await navigator.clipboard.writeText(
            certificateId
          );

          const originalHTML =
            button.innerHTML;

          button.innerHTML = `
            <i class="bi bi-check2"></i>
          `;

          button.classList.remove(
            "btn-outline-secondary"
          );

          button.classList.add(
            "btn-success"
          );

          setTimeout(() => {

            button.innerHTML =
              originalHTML;

            button.classList.remove(
              "btn-success"
            );

            button.classList.add(
              "btn-outline-secondary"
            );

          }, 1500);

        } catch (error) {

          console.error(
            "Could not copy certificate ID:",
            error
          );

          alert(
            `Certificate ID: ${certificateId}`
          );

        }

      });

    });
}

/* =========================================================
   WORKSHOPS & TRAINING
========================================================= */

function renderWorkshops() {
  const workshopsGrid =
    document.getElementById("workshopsGrid");

  const workshopsEmpty =
    document.getElementById("workshopsEmpty");

  if (!workshopsGrid) {
    return;
  }

  const workshops =
    state.workshops || [];

  workshopsGrid.innerHTML =
    workshops
      .map(workshop => {

        const skills =
          workshop.skills || [];

        return `
          <div class="col-md-6 col-xl-4">

            <article class="cert-card reveal">

              <!-- Workshop header -->
              <div
                class="cert-image-wrap d-flex align-items-center justify-content-center"
              >

                <div class="text-center">

                  <div class="mb-2">

                    <i
                      class="bi bi-easel2-fill text-primary"
                      style="font-size: 3.5rem;"
                    ></i>

                  </div>

                  <div class="fw-bold">
                    TECHNICAL WORKSHOP
                  </div>

                  <div class="small text-secondary mt-1">
                    Certificate of Completion
                  </div>

                </div>

              </div>

              <!-- Workshop information -->
              <div class="cert-body">

                <!-- Category + Year -->
                <div
                  class="d-flex justify-content-between align-items-start gap-2"
                >

                  <span class="tag">
                    ${escapeHtml(workshop.category)}
                  </span>

                  ${
                    workshop.year
                      ? `
                        <span class="small text-secondary">
                          ${escapeHtml(workshop.year)}
                        </span>
                      `
                      : ""
                  }

                </div>

                <!-- Workshop title -->
                <h3 class="h5 mt-3 mb-1">
                  ${escapeHtml(workshop.name)}
                </h3>

                <!-- Provider -->
                <div class="fw-semibold">
                  ${escapeHtml(workshop.provider)}
                </div>

                <!-- Date -->
                ${
                  workshop.date
                    ? `
                      <div
                        class="small text-secondary mt-2"
                      >
                        <i class="bi bi-calendar3 me-1"></i>
                        ${escapeHtml(workshop.date)}
                      </div>
                    `
                    : ""
                }

                <!-- Description -->
                <p class="text-secondary small mt-2 mb-3">
                  ${escapeHtml(workshop.description)}
                </p>

                <!-- Skills -->
                <div class="d-flex flex-wrap gap-2 mb-3">

                  ${skills
                    .map(
                      skill => `
                        <span class="tag">
                          ${escapeHtml(skill)}
                        </span>
                      `
                    )
                    .join("")}

                </div>

                <!-- Certificate action -->
                ${
                  workshop.previewPages && workshop.previewPages.length
                    ? `
                      <div class="mt-3">

                        <button
                          type="button"
                          class="btn btn-primary rounded-pill view-workshop-certificate"
                          data-title="${escapeHtml(
                            workshop.name
                          )}"
                          data-provider="${escapeHtml(
                            workshop.provider
                          )}"
                          data-preview-pages="${escapeHtml(JSON.stringify(workshop.previewPages || []))}"
                          data-type="pdf"
                        >

                          <i class="bi bi-eye me-1"></i>
                          View Certificate

                        </button>

                      </div>
                    `
                    : ""
                }

              </div>

            </article>

          </div>
        `;
      })
      .join("");

  if (workshopsEmpty) {
    workshopsEmpty.classList.toggle(
      "d-none",
      workshops.length > 0
    );
  }

  bindWorkshopCertificateButtons();

  revealElements();
}


/* =========================================================
   WORKSHOP CERTIFICATE VIEWER
========================================================= */

function bindWorkshopCertificateButtons() {
  document
    .querySelectorAll(".view-workshop-certificate")
    .forEach(button => {

      button.addEventListener("click", () => {

        openDocumentViewer({
          title: button.dataset.title,
          subtitle: button.dataset.provider,
          previewPages: button.dataset.previewPages,
          type: button.dataset.type
        });

      });

    });
}


/* =========================================================
   SKILLS
========================================================= */

function renderSkills() {
  document.getElementById("skillsGrid").innerHTML =
    state.skills
      .map(
        skillGroup => `
          <div class="col-md-6 col-xl-4">

            <article class="skill-card reveal">

              <div class="skill-icon">
                <i class="bi ${escapeHtml(skillGroup.icon)}"></i>
              </div>

              <h3 class="h5 mt-3">
                ${escapeHtml(skillGroup.name)}
              </h3>

              <div class="d-flex flex-wrap gap-2 mt-3">
                ${skillGroup.skills
                  .map(
                    skill => `
                      <span class="tag">
                        ${escapeHtml(skill)}
                      </span>
                    `
                  )
                  .join("")}
              </div>

            </article>

          </div>
        `
      )
      .join("");
}


/* =========================================================
   ACHIEVEMENTS
========================================================= */

function renderAchievements() {
  document.getElementById("achievementsGrid").innerHTML =
    state.achievements
      .map(
        achievement => `
          <div class="col-md-6 col-lg-6">

            <article class="achievement-card reveal">

              <div class="achievement-body">

                <!-- Achievement icon -->
                <div class="achievement-icon">
                  <i class="bi ${escapeHtml(achievement.icon)}"></i>
                </div>

                <!-- Achievement detail -->
                <div class="section-kicker mt-4">
                  ${escapeHtml(achievement.detail)}
                </div>

                <!-- Achievement title -->
                <h3 class="h5 mt-2">
                  ${escapeHtml(achievement.title)}
                </h3>

                <!-- Description -->
                <p class="text-secondary mb-4">
                  ${escapeHtml(achievement.description)}
                </p>

                <!-- Credential Details -->
                ${
                  achievement.organizedBy ||
                  achievement.testPaper ||
                  achievement.registrationNumber ||
                  achievement.verificationId
                    ? `
                      <div
                        class="credential-details mt-3 p-3 rounded-3"
                        style="
                          background: var(--surface-2);
                          border: 1px solid var(--border);
                        "
                      >

                        <div
                          class="small fw-bold text-uppercase text-secondary mb-3"
                        >
                          Credential Details
                        </div>

                        ${
                          achievement.organizedBy
                            ? `
                              <div class="credential-field mb-3">

                                <div class="small text-secondary mb-1">
                                  Organized By
                                </div>

                                <div class="small fw-semibold">
                                  ${escapeHtml(
                                    achievement.organizedBy
                                  )}
                                </div>

                              </div>
                            `
                            : ""
                        }

                        ${
                          achievement.testPaper
                            ? `
                              <div class="credential-field mb-3">

                                <div class="small text-secondary mb-1">
                                  Test Paper
                                </div>

                                <div class="small fw-semibold">
                                  ${escapeHtml(
                                    achievement.testPaper
                                  )}
                                </div>

                              </div>
                            `
                            : ""
                        }

                        ${
                          achievement.registrationNumber
                            ? `
                              <div class="credential-field mb-3">

                                <div class="small text-secondary mb-1">
                                  Registration Number
                                </div>

                                <div class="small fw-semibold">
                                  ${escapeHtml(
                                    achievement.registrationNumber
                                  )}
                                </div>

                              </div>
                            `
                            : ""
                        }

                        ${
                          achievement.verificationId
                            ? `
                              <div class="credential-field">

                                <div class="small text-secondary mb-1">
                                  Document Verification Hash
                                </div>

                                <div
                                  class="d-flex align-items-center justify-content-between gap-2"
                                >

                                  <code
                                    class="small text-break"
                                    style="
                                      color: var(--text);
                                      word-break: break-all;
                                    "
                                  >
                                    ${escapeHtml(
                                      achievement.verificationId
                                    )}
                                  </code>

                                  <button
                                    type="button"
                                    class="btn btn-sm btn-outline-secondary rounded-pill copy-achievement-id flex-shrink-0"
                                    data-verification-id="${escapeHtml(
                                      achievement.verificationId
                                    )}"
                                    title="Copy verification ID"
                                    aria-label="Copy verification ID"
                                  >
                                    <i class="bi bi-copy"></i>
                                  </button>

                                </div>

                              </div>
                            `
                            : ""
                        }

                      </div>
                    `
                    : ""
                }

              </div>

            </article>

          </div>
        `
      )
      .join("");

  bindAchievementVerificationButtons();

  revealElements();
}

/* =========================================================
   COPY ACHIEVEMENT ID
========================================================= */

function bindAchievementVerificationButtons() {
  document
    .querySelectorAll(".copy-achievement-id")
    .forEach(button => {

      button.addEventListener("click", async () => {

        const verificationId =
          button.dataset.verificationId;

        try {

          await navigator.clipboard.writeText(
            verificationId
          );

          const originalHTML =
            button.innerHTML;

          button.innerHTML = `
            <i class="bi bi-check2"></i>
          `;

          button.classList.remove(
            "btn-outline-secondary"
          );

          button.classList.add(
            "btn-success"
          );

          setTimeout(() => {

            button.innerHTML =
              originalHTML;

            button.classList.remove(
              "btn-success"
            );

            button.classList.add(
              "btn-outline-secondary"
            );

          }, 1500);

        } catch (error) {

          console.error(
            "Could not copy verification ID:",
            error
          );

          alert(
            `Document Verification Hash:: ${verificationId}`
          );
        }

      });

    });
}


/* =========================================================
   DOCUMENT VAULT
========================================================= */

function renderDocuments() {
  document.getElementById("documentsGrid").innerHTML =
    state.documents
      .map(
        documentItem => `
          <div class="col-md-6">

            <article class="document-card reveal">

              <div class="d-flex align-items-start gap-3">

                <div class="document-icon">
                  <i
                    class="bi ${
                      documentItem.type === "image"
                        ? "bi-image"
                        : "bi-file-earmark-pdf"
                    }"
                  ></i>
                </div>

                <div class="flex-grow-1">

                  <div class="section-kicker">
                    ${escapeHtml(documentItem.category)}
                  </div>

                  <h3 class="h5 mt-2 mb-1">
                    ${escapeHtml(documentItem.title)}
                  </h3>

                  <p class="text-secondary small mb-3">
                    ${escapeHtml(documentItem.description)}
                  </p>

                  <div class="document-actions">

                    <button
                      class="btn btn-sm btn-primary rounded-pill view-document"
                      data-title="${escapeHtml(documentItem.title)}"
                      data-subtitle="${escapeHtml(documentItem.category)}"
                      data-preview-pages="${escapeHtml(JSON.stringify(documentItem.previewPages || []))}"
                      data-type="${escapeHtml(documentItem.type)}"
                    >
                      <i class="bi bi-eye me-1"></i>
                      View Document
                    </button>

                  </div>

                </div>

              </div>

            </article>

          </div>
        `
      )
      .join("");

  bindDocumentButtons();
  revealElements();
}


/* =========================================================
   WATERMARKED DOCUMENT VIEWER
========================================================= */

function bindDocumentButtons() {
  document
    .querySelectorAll(".view-document")
    .forEach(button => {
      button.addEventListener("click", () =>
        openDocumentViewer(button.dataset)
      );
    });
}

function normalizePreviewPages(value) {
  let pages = value;

  if (typeof pages === "string") {
    try {
      pages = JSON.parse(pages);
    } catch (error) {
      console.error("Invalid document preview page list:", error);
      return [];
    }
  }

  if (!Array.isArray(pages)) {
    return [];
  }

  return pages.filter(page =>
    typeof page === "string" &&
    page.startsWith("assets/documents/previews/") &&
    !page.startsWith("//") &&
    !page.includes("..")
  );
}

function openDocumentViewer({
  title = "Document preview",
  subtitle = "",
  previewPages = []
}) {
  const modalElement = document.getElementById("documentModal");
  const viewer = document.getElementById("documentViewer");
  const modal = bootstrap.Modal.getOrCreateInstance(modalElement);
  const pages = normalizePreviewPages(previewPages);

  document.getElementById("documentModalTitle").textContent = title;
  document.getElementById("documentModalSubtitle").textContent = subtitle;
  viewer.innerHTML = "";
  viewer.scrollTop = 0;

  if (!pages.length) {
    const message = document.createElement("div");
    message.className = "document-viewer-message";
    message.innerHTML = `
      <i class="bi bi-exclamation-circle" aria-hidden="true"></i>
      <strong>Watermarked preview not available</strong>
      <span>This document has not been processed yet. Run the local watermarking script and publish its generated preview pages.</span>
    `;
    viewer.appendChild(message);
    modal.show();
    return;
  }

  const stack = document.createElement("div");
  stack.className = "document-preview-stack";
  stack.addEventListener("contextmenu", event => event.preventDefault());
  stack.addEventListener("dragstart", event => event.preventDefault());

  pages.forEach((pagePath, index) => {
    const figure = document.createElement("figure");
    figure.className = "document-preview-page";

    const image = document.createElement("img");
    image.src = safeUrl(pagePath);
    image.alt = `${title} — page ${index + 1} of ${pages.length}`;
    image.loading = index === 0 ? "eager" : "lazy";
    image.decoding = "async";
    image.draggable = false;

    image.addEventListener("error", () => {
      figure.classList.add("is-broken");
      figure.innerHTML = `
        <div class="document-page-error">
          <i class="bi bi-image-alt" aria-hidden="true"></i>
          <span>Preview page ${index + 1} could not be loaded.</span>
        </div>
      `;
    }, { once: true });

    const caption = document.createElement("figcaption");
    caption.textContent = `Page ${index + 1} of ${pages.length} · Watermarked portfolio copy`;

    figure.appendChild(image);
    figure.appendChild(caption);
    stack.appendChild(figure);
  });

  viewer.appendChild(stack);
  modal.show();
}

/* =========================================================
   CERTIFICATE / UI TOAST
========================================================= */

function showToast(message) {
  const container =
    document.getElementById("toastContainer");

  if (!container) {
    alert(message);
    return;
  }

  const toastId =
    `toast-${Date.now()}`;

  const wrapper =
    document.createElement("div");

  wrapper.innerHTML = `
    <div
      id="${toastId}"
      class="toast"
      role="status"
      aria-live="polite"
      aria-atomic="true"
    >

      <div class="d-flex">

        <div class="toast-body">
          ${escapeHtml(message)}
        </div>

        <button
          type="button"
          class="btn-close me-2 m-auto"
          data-bs-dismiss="toast"
          aria-label="Close"
        ></button>

      </div>

    </div>
  `;

  container.appendChild(wrapper);

  const toastElement =
    document.getElementById(toastId);

  const toast =
    new bootstrap.Toast(toastElement, {
      delay: 3500
    });

  toast.show();

  toastElement.addEventListener(
    "hidden.bs.toast",
    () => wrapper.remove()
  );
}


/* =========================================================
   SEARCH / FILTERS
========================================================= */

function setupSearchAndFilters() {
  document
    .getElementById("certSearch")
    .addEventListener(
      "input",
      renderCertifications
    );

  document
    .getElementById("certCategory")
    .addEventListener(
      "change",
      renderCertifications
    );
}


/* =========================================================
   THEME
========================================================= */

function setupTheme() {
  const toggle =
    document.getElementById("themeToggle");

  const stored =
    localStorage.getItem("portfolio-theme");

  const preferred =
    stored ||
    (
      matchMedia(
        "(prefers-color-scheme: dark)"
      ).matches
        ? "dark"
        : "light"
    );

  applyTheme(preferred);

  toggle.addEventListener("click", () => {
    applyTheme(
      document.documentElement.dataset.theme === "dark"
        ? "light"
        : "dark"
    );
  });
}


function applyTheme(theme) {
  document.documentElement.dataset.theme =
    theme;

  localStorage.setItem(
    "portfolio-theme",
    theme
  );

  document.getElementById(
    "themeToggle"
  ).innerHTML =
    theme === "dark"
      ? '<i class="bi bi-sun-fill"></i>'
      : '<i class="bi bi-moon-stars-fill"></i>';
}


/* =========================================================
   SCROLL PROGRESS
========================================================= */

function setupScrollProgress() {
  const progress =
    document.getElementById(
      "scroll-progress"
    );

  const update = () => {
    const scrollTop = scrollY;

    const documentHeight =
      document.documentElement.scrollHeight -
      innerHeight;

    const percentage =
      documentHeight > 0
        ? (scrollTop / documentHeight) * 100
        : 0;

    progress.style.width =
      `${percentage}%`;
  };

  addEventListener(
    "scroll",
    update,
    { passive: true }
  );

  update();
}


/* =========================================================
   MOBILE NAV
========================================================= */

function setupNavCollapse() {
  document
    .querySelectorAll(
      "#mainNav .nav-link"
    )
    .forEach(link => {
      link.addEventListener("click", () => {

        const menu =
          document.getElementById(
            "mainNav"
          );

        const collapse =
          bootstrap.Collapse.getInstance(
            menu
          );

        if (collapse) {
          collapse.hide();
        }

      });
    });
}


/* =========================================================
   REVEAL ANIMATIONS
========================================================= */

function revealElements() {
  const elements =
    document.querySelectorAll(
      ".reveal:not(.observer-bound)"
    );

  if (!("IntersectionObserver" in window)) {
    elements.forEach(
      element =>
        element.classList.add("show")
    );

    return;
  }

  const observer =
    new IntersectionObserver(
      entries => {
        entries.forEach(entry => {

          if (entry.isIntersecting) {

            entry.target.classList.add(
              "show"
            );

            observer.unobserve(
              entry.target
            );

          }

        });
      },
      {
        threshold: 0.08
      }
    );

  elements.forEach(element => {

    element.classList.add(
      "observer-bound"
    );

    observer.observe(element);

  });
}


/* =========================================================
   FATAL ERROR
========================================================= */

function showFatalError(error) {
  console.error(error);

  document.body.insertAdjacentHTML(
    "afterbegin",
    `
      <div
        class="alert alert-danger rounded-0 mb-0 text-center"
      >
        Portfolio data could not be loaded.
        Check the browser console and file paths.
      </div>
    `
  );
}


/* =========================================================
   INITIALIZATION
========================================================= */

async function init() {
  try {

    setupTheme();

    setupScrollProgress();

    await loadAllData();

    renderProfile();

    renderEducation();

    renderMinors();

    renderExperience();

    renderProjectFilters();

    renderProjects();

    renderCertCategories();

    renderCertifications();

    renderWorkshops();

    renderSkills();

    renderAchievements();

    renderDocuments();

    setupSearchAndFilters();

    setupNavCollapse();

    revealElements();

  } catch (error) {

    showFatalError(error);

  }
}


document.addEventListener(
  "DOMContentLoaded",
  init
);