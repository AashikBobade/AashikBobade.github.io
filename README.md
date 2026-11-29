# Portfolio Website

A responsive, JSON-driven portfolio website built with HTML, CSS, Bootstrap and vanilla JavaScript. The site loads profile and portfolio content from JSON files, so most content can be updated without changing the page layout.

## Technology

- **Frontend:** HTML5, CSS3, Bootstrap 5, Bootstrap Icons and vanilla JavaScript.
- **Content:** JSON files loaded by the frontend using `fetch()`.
- **Document previews:** Python, PyMuPDF and Pillow for generating watermarked page images.
- **Hosting:** GitHub Pages with GitHub Actions deployment.

## Repository structure

```text
portfolio/
├── .github/
│   └── workflows/
│       └── deploy.yml
├── assets/
│   ├── images/
│   └── documents/
│       └── previews/
│           └── <document-id>/
│               ├── page-001.webp
│               └── ...
├── css/
│   └── style.css
├── data/
│   ├── achievements.json
│   ├── certifications.json
│   ├── documents.json
│   ├── education.json
│   ├── experience.json
│   ├── minors.json
│   ├── profile.json
│   ├── projects.json
│   ├── skills.json
│   └── workshops.json
├── js/
│   └── main.js
├── scripts/
│   └── watermark_documents.py
├── index.html
├── requirements-documents.txt
├── .gitignore
├── README.md
└── README-WATERMARKED-DOCUMENTS.md
```

Local-only files created during document processing are not published:

```text
private-documents/             # Original source documents
scripts/documents.local.json   # Local document-processing manifest
.venv/                         # Python virtual environment
```

## Update content

Edit the relevant JSON file in `data/`:

- `profile.json` — introductory content, links, profile cards and quick profile.
- `education.json` and `minors.json` — education history and academic minors.
- `experience.json` — professional, internship and teaching experience.
- `projects.json` — project descriptions, technology stacks and links.
- `certifications.json` and `workshops.json` — credentials and workshops.
- `skills.json` and `achievements.json` — technical skills and achievements.
- `documents.json` — supporting documents and their preview metadata.

Keep JSON valid and ensure referenced asset paths match the files in the repository. Layout and rendering changes belong in `index.html`, `css/style.css` and `js/main.js`.

## Run the portfolio locally

Do not open `index.html` directly with `file://`. The site loads JSON using `fetch()`, so serve it over HTTP.

From the repository root:

```bash
python3 -m http.server 8000
```

Open:

```text
http://localhost:8000
```

Stop the local server with `Ctrl+C`.

## Documents and privacy

The Document Vault displays watermarked image previews generated from supported PDF and image files. The processing workflow and commands are described in [`README-WATERMARKED-DOCUMENTS.md`](README-WATERMARKED-DOCUMENTS.md).

Generated previews under `assets/documents/previews/` are public because they are served by GitHub Pages. Local originals and the processing manifest are kept outside the published repository using `.gitignore` rules. Only publish documents that are suitable for public viewing; watermarks discourage reuse but do not prevent copying or screenshots.

## Publish with GitHub Pages

Create a repository named:

```text
YOUR_GITHUB_USERNAME.github.io
```

If the repository is already connected to the local project, publish updates with:

```bash
git add -A
git commit -m "Update portfolio"
git push origin main
```

For a new local repository, the initial setup is:

```bash
git init
git add .
git commit -m "Initial portfolio"
git branch -M main
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/YOUR_GITHUB_USERNAME.github.io.git
git push -u origin main
```

In GitHub, open **Settings → Pages → Build and deployment** and select **GitHub Actions** as the source. The workflow in `.github/workflows/deploy.yml` deploys the site when changes are pushed to `main`.

The published site will be available at:

```text
https://YOUR_GITHUB_USERNAME.github.io/
```
