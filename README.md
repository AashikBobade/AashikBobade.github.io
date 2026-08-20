# Aashik Arun Bobade — GitHub Pages Portfolio

A responsive, JSON-driven portfolio built with HTML, CSS, Bootstrap and vanilla JavaScript.

## 1. Personalize
Edit:
- `data/profile.json`
- `data/education.json`
- `data/experience.json`
- `data/projects.json`
- `data/certifications.json`
- `data/skills.json`
- `data/achievements.json`
- `data/documents.json`

## 2. Replace placeholders
- Replace `assets/images/profile.svg` with your photo and update `index.html` if the filename changes.
- Replace `assets/documents/Aashik_Bobade_Resume.pdf` with your real resume.
- Replace every `REPLACE_*.pdf` file reference with your actual public document.

## 3. Run locally

Do NOT open `index.html` with `file://` because the site loads JSON with `fetch()`.

From the repository root:

```bash
python3 -m http.server 8000
```

Then open:

```text
http://localhost:8000
```

Optional asset check:

```bash
python3 scripts/check_links.py
```

## 4. Create the GitHub repository

For a user site, name it:

```text
YOUR_GITHUB_USERNAME.github.io
```

## 5. Push

```bash
git init
git add .
git commit -m "Initial portfolio"
git branch -M main
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/YOUR_GITHUB_USERNAME.github.io.git
git push -u origin main
```

## 6. Enable Pages

GitHub:
`Repository → Settings → Pages → Build and deployment → Source: GitHub Actions`

The included `.github/workflows/deploy.yml` deploys on every push to `main`.

## 7. Website

```text
https://YOUR_GITHUB_USERNAME.github.io/
```

## Privacy

GitHub Pages sites are public. Only publish documents you are comfortable making public. Do not publish Aadhaar, PAN, passport, bank information, private addresses or similar sensitive data.

## Future upgrades

Custom domain, project case-study pages, blog, analytics, contact form, automated certificate thumbnails and GitHub Actions checks.
