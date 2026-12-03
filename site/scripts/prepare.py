"""Turns the GitHub wiki into the docs/ folder that MkDocs uses.

- Home.md becomes index.md (the site's home page).
- Links between wiki pages have no extension ([text](02-bases#anchor));
  MkDocs needs the file name (02-bases.md#anchor).
- Special wiki pages (_Sidebar, _Footer) are not published.
- The nav: block of mkdocs.yml is rewritten from the wiki pages: fixed pages
  first and last, the extra pages listed in EXTRA right after the study guide,
  every NN-name.md in order, the optional portfolio bonus, the pages listed in
  AFTER_BONUS, and the cheatsheet.
"""

import json
import re
import shutil
import sys
from pathlib import Path

wiki = Path(sys.argv[1])
docs = Path(sys.argv[2])
mkdocs_yml = Path(__file__).resolve().parent.parent / 'mkdocs.yml'

pages = {p.stem: p for p in wiki.glob('*.md') if not p.stem.startswith('_')}
target = {name: ('index' if name == 'Home' else name) for name in pages}

# [text](page) or [text](page#anchor); URLs and paths with an extension are left alone.
link = re.compile(r'\]\(([A-Za-z0-9._-]+?)(#[^)\s]*)?\)')


def fix(match: re.Match) -> str:
    name, anchor = match.group(1), match.group(2) or ''
    if name not in target:
        return match.group(0)
    return f']({target[name]}.md{anchor})'


if docs.exists():
    shutil.rmtree(docs)
docs.mkdir(parents=True)

for name, path in pages.items():
    text = link.sub(fix, path.read_text(encoding='utf-8'))
    (docs / f'{target[name]}.md').write_text(text, encoding='utf-8')
    print(f'{path.name} -> {target[name]}.md')


# Fixed pages that open and close the menu.
FIRST = [('Inicio', 'index.md'), ('Guía de estudio', 'study-guide.md')]
LAST = [('Hoja de atajos', 'cheatsheet.md')]
# Pages that are not a part of the course but belong in the menu, right after the
# study guide. They are optional: a page only enters the menu if it exists in the wiki.
EXTRA = ['ci-cd-y-despliegue', 'formato-del-codigo', 'nuevo-proyecto']
# Pages that go beyond or review the whole course, in this order: the
# micro-frontends class, the MCP page, then the interview page. They go after every numbered
# part and the portfolio bonus, so a new part never lands below them. Also optional.
AFTER_BONUS = ['microfrontends', 'mcp', 'entrevista-angular']
numbered = re.compile(r'\d\d-[a-z0-9-]+')

known = {'Home', 'study-guide', 'cheatsheet', *EXTRA, *AFTER_BONUS}
unknown = sorted(n for n in pages if n not in known and not numbered.fullmatch(n))
if unknown:
    sys.exit(f'Pages not in the menu (rename to NN-name or add to prepare.py): {unknown}')


def title(name: str) -> str:
    for line in pages[name].read_text(encoding='utf-8').splitlines():
        if line.startswith('# '):
            return line[2:].strip()
    sys.exit(f'{name}.md has no "# " heading to use as menu title')



def quote(label: str) -> str:
    return label.replace("'", "''")


def entry(label: str, file: str, indent: int = 2) -> str:
    return f"{' ' * indent}- '{quote(label)}': {file}\n"


def prepare_portfolio_bonus(source: Path, destination: Path) -> str:
    """Copy the reviewed export and return its menu section."""
    if not source.exists():
        return ""
    manifest = json.loads((source / "navigation.json").read_text(encoding="utf-8"))
    if not isinstance(manifest, list) or not manifest:
        sys.exit("Portfolio bonus requires navigation groups")

    def heading(path: Path) -> str:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                return line[2:].strip()
        sys.exit(f"Portfolio bonus page {path.name} has no title")

    names = {"index"}
    menu = "  - 'Bonus: CV/Portfolio Angular':\n"
    menu += entry("Construye tu portfolio", "portfolio-bonus/index.md", indent=6)
    for group in manifest:
        menu += f"      - '{quote(group['title'])}':\n"
        if not group["pages"]:
            sys.exit("Portfolio bonus navigation group has no pages")
        for name in group["pages"]:
            if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]*", name) or name in names:
                sys.exit("Portfolio bonus contains an invalid or duplicate page name")
            names.add(name)
            menu += entry(heading(source / f"{name}.md"), f"portfolio-bonus/{name}.md", indent=10)

    files = {f"{name}.md" for name in names}
    if {path.name for path in source.iterdir()} != files | {"navigation.json"}:
        sys.exit("Portfolio bonus contains files outside its export manifest")
    destination.mkdir()
    for name in sorted(files):
        path = source / name
        if not path.is_file() or path.is_symlink():
            sys.exit("Portfolio bonus page is not a regular file")
        shutil.copyfile(path, destination / name)
    return menu


extra = [(title(n), f'{n}.md') for n in EXTRA if n in pages]
parts = [(title(n), f'{n}.md') for n in sorted(pages) if numbered.fullmatch(n)]
after_bonus = [(title(n), f'{n}.md') for n in AFTER_BONUS if n in pages]
bonus = prepare_portfolio_bonus(mkdocs_yml.parent / 'portfolio-bonus', docs / 'portfolio-bonus')
nav = ('nav:\n' + ''.join(entry(*e) for e in FIRST + extra + parts) + bonus
       + ''.join(entry(*e) for e in after_bonus + LAST))

config = mkdocs_yml.read_text(encoding='utf-8')
config, count = re.subn(r'^nav:\n(?:[ \t]+.*\n)+', nav, config, count=1, flags=re.M)
if count != 1:
    sys.exit('mkdocs.yml has no nav: block to rewrite')
mkdocs_yml.write_text(config, encoding='utf-8')
print('nav rewritten with', len(parts), 'numbered pages and', len(extra), 'extra pages')
