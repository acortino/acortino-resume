# acortino — Resume

English and French resumes rendered from YAML using two shared LaTeX templates and Python/Jinja2.

## Generated resumes

| Language | ATS-friendly | Design |
| --- | --- | --- |
| English | [PDF](dist/anthony-cortinovis-resume-ats.pdf) | [PDF](dist/anthony-cortinovis-resume.pdf) |
| French | [PDF](dist/anthony-cortinovis-resume-ats-fr.pdf) | [PDF](dist/anthony-cortinovis-resume-fr.pdf) |

Existing English paths are unchanged. Use ATS PDFs for job portals and design PDFs for direct applications.

## Source files

- `resume-data.yml`: the bilingual source of truth (shared facts and localized text).
- `scripts/render_resume.py`: rendering and localized labels.
- `templates/`: shared ATS and design templates.
- `.github/workflows/build.yml`: build, validation and publication.
- `build/`: intermediate files; `dist/`: final PDFs.

Use plain strings for language-independent values such as names and technology names. Use `en`/`fr` mappings for translated fields (including each bullet). Employment and education dates are stored once as `dates: {from: "2023-02", to: "2026-01"}`; use `null` for an ongoing position and four-digit years for education. The renderer formats them for each language. All translation mappings must include both nonempty strings. Do not edit generated LaTeX by hand.

Example:

```yaml
role:
  en: Senior Software Engineer
  fr: Ingénieur logiciel senior
dates:
  from: "2023-02"
  to: "2026-01"
technologies:
  - Java
  - Spring Boot
```

## Local build

Install Python 3.12+, TeX Live (including French language support and Raleway), latexmk and pdftotext.

```bash
python -m pip install pyyaml jinja2
python scripts/render_resume.py
```

The default renders all four variants. Use `--language fr` or `--language en` for a single language.

```bash
mkdir -p dist
for name in resume-ats resume-design resume-ats-fr resume-design-fr; do
  latexmk -pdf -interaction=nonstopmode -halt-on-error \
    -output-directory=build "build/$name.tex" || exit 1
done
cp build/resume-ats.pdf dist/anthony-cortinovis-resume-ats.pdf
cp build/resume-design.pdf dist/anthony-cortinovis-resume.pdf
cp build/resume-ats-fr.pdf dist/anthony-cortinovis-resume-ats-fr.pdf
cp build/resume-design-fr.pdf dist/anthony-cortinovis-resume-fr.pdf
```

## ATS text extraction

```bash
pdftotext dist/anthony-cortinovis-resume-ats.pdf build/ats.txt
pdftotext dist/anthony-cortinovis-resume-ats-fr.pdf build/ats-fr.txt
cat build/ats.txt build/ats-fr.txt
```

## GitHub Actions

Pull requests and pushes to main validate bilingual data, build all four PDFs and check English and French ATS text extraction. All PDFs are uploaded as a workflow artifact; generated files are committed only on main.

Keep the ATS template conservative (no columns, icons or visual-only elements). Review both languages and both layouts after changing content.
