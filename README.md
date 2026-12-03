# Guía de Angular: de básico a intermedio

Guía de estudio de Angular en español: teoría de cada tema, una hoja de atajos
y preguntas de entrevista de nivel senior con su respuesta. Se basa en los
ejercicios del curso [Angular: De cero a experto](https://www.udemy.com/course/angular-fernando-herrera/)
de Fernando Herrera en Udemy.

**El contenido está en la [wiki de este repositorio](https://github.com/Reskyon/angular-wiki/wiki).**

- [Guía de estudio](https://github.com/Reskyon/angular-wiki/wiki/study-guide): índice y ruta recomendada.
- [CI/CD y despliegue](https://github.com/Reskyon/angular-wiki/wiki/ci-cd-y-despliegue): cómo se publican las
  aplicaciones y esta wiki.
- [Parte 1: TypeScript sin framework](https://github.com/Reskyon/angular-wiki/wiki/01-typescript-intro)
- [Parte 2: Angular](https://github.com/Reskyon/angular-wiki/wiki/02-bases)
- [Parte 3: GIFs App](https://github.com/Reskyon/angular-wiki/wiki/03-gifs-app)
- [Parte 4: Country App](https://github.com/Reskyon/angular-wiki/wiki/04-country-app)
- [Parte 5: Pipes App](https://github.com/Reskyon/angular-wiki/wiki/05-pipes-app)
- [Parte 6: Reactive Forms App](https://github.com/Reskyon/angular-wiki/wiki/06-reactive-forms-app)
- [Parte 7: Lifecycle Hooks](https://github.com/Reskyon/angular-wiki/wiki/07-lifecycle-hooks)
- [Parte 8: Maps App](https://github.com/Reskyon/angular-wiki/wiki/08-maps-app)
- [Parte 9: Teslo Shop](https://github.com/Reskyon/angular-wiki/wiki/09-teslo-shop)
- [Microfrontends en Angular](https://github.com/Reskyon/angular-wiki/wiki/microfrontends): una
  clase de arquitectura sobre cómo partir una aplicación entre varios equipos.
- [MCP en Angular](https://github.com/Reskyon/angular-wiki/wiki/mcp): cómo conectar un asistente de IA con
  las herramientas de Angular.
- [Angular: preguntas y respuestas de entrevista](https://github.com/Reskyon/angular-wiki/wiki/entrevista-angular):
  40 preguntas por nivel, de principiante a experto.
- [Hoja de atajos de Angular](https://github.com/Reskyon/angular-wiki/wiki/cheatsheet)
- [Formato del código](https://github.com/Reskyon/angular-wiki/wiki/formato-del-codigo): Prettier, ESLint y
  formateo al guardar.
- [Plantilla de un proyecto nuevo](https://github.com/Reskyon/angular-wiki/wiki/nuevo-proyecto): los pasos
  para dejar un proyecto recién creado igual que los demás.

Versión web: [angular-wiki.reskyon.com](https://angular-wiki.reskyon.com/).

Las aplicaciones de ejemplo están publicadas en:

| Parte                       | Aplicación                                                             |
| --------------------------- | ---------------------------------------------------------------------- |
| Parte 2: Angular            | [angular-basics.reskyon.com](https://angular-basics.reskyon.com)       |
| Parte 3: GIFs App           | [angular-gifs.reskyon.com](https://angular-gifs.reskyon.com)           |
| Parte 4: Country App        | [angular-country.reskyon.com](https://angular-country.reskyon.com)     |
| Parte 5: Pipes App          | [angular-pipes.reskyon.com](https://angular-pipes.reskyon.com)         |
| Parte 6: Reactive Forms App | [angular-forms.reskyon.com](https://angular-forms.reskyon.com)         |
| Parte 7: Lifecycle Hooks    | [angular-lifecycle.reskyon.com](https://angular-lifecycle.reskyon.com) |
| Parte 8: Maps App           | [angular-maps.reskyon.com](https://angular-maps.reskyon.com)           |

## Cómo se actualiza

Esta wiki es una **copia de sólo lectura**. Se escribe en un repositorio
privado de estudio y una GitHub Action la copia aquí cada vez que cambia, así
que cualquier edición hecha directamente en esta wiki se pierde en la
siguiente copia. El recorrido completo (de la edición a la web, con diagramas) está en
[CI/CD y despliegue](https://github.com/Reskyon/angular-wiki/wiki/ci-cd-y-despliegue). Sólo los
colaboradores de Reskyon pueden escribir en este
repositorio y en su wiki.

## Cómo se construye el sitio web

La versión web es un sitio estático generado con
[MkDocs](https://www.mkdocs.org/) y el tema
[Material for MkDocs](https://squidfunk.github.io/mkdocs-material/), servido
por Nginx en Coolify. La interfaz (barra lateral, buscador, modo claro y
oscuro, botón de copiar código) es la del tema; `site/mkdocs.yml` sólo la
configura.

```text
Reskyon/angular-wiki
├── Dockerfile            ← lo usa Coolify
├── wiki-ref              ← commit de la wiki a publicar (lo actualiza la Action)
├── README.md
└── site/
    ├── mkdocs.yml        ← configuración del sitio y del tema
    ├── nginx.conf        ← cómo se sirve el sitio
    └── scripts/
        └── prepare.py    ← convierte los .md de la wiki al formato de MkDocs
```

### De la wiki al HTML

Todo pasa durante el `docker build`, no cuando alguien visita la página:

```text
wiki-ref (commit de la wiki)
   │
   ▼
git clone de la wiki pública ──► checkout de ese commit exacto
   │
   ▼
scripts/prepare.py ──► docs/
   │   Home.md → index.md (portada)
   │   [texto](02-bases#ancla) → [texto](02-bases.md#ancla)
   ▼
mkdocs build --strict ──► HTML estático
   │   lee docs/*.md + mkdocs.yml
   │   convierte Markdown → HTML con la plantilla de Material
   │   genera el índice del buscador (JSON)
   │   falla si un enlace o ancla no existe
   ▼
nginx:alpine sirve el sitio en angular-wiki.reskyon.com
```

- **`prepare.py` es el puente entre los dos formatos.** La wiki de GitHub
  enlaza páginas por su nombre, sin extensión; MkDocs necesita el archivo
  `.md` para resolver el enlace. El script sólo reescribe esos enlaces y
  renombra la portada: el contenido no cambia. Corre únicamente en la etapa
  de build; la imagen final de Nginx sólo lleva el HTML generado.
- **El menú se genera solo.** `prepare.py` reescribe el bloque `nav:` de
  `mkdocs.yml`: Inicio y Guía de estudio primero, después cada página
  `NN-nombre.md` ordenada por número (con su primer `# ` como título) y la
  Hoja de atajos al final. Una página nueva `NN-nombre.md` aparece sin tocar
  nada. Las páginas que no son una parte del curso (`ci-cd-y-despliegue`,
  `formato-del-codigo`, `nuevo-proyecto`) se declaran en la lista `EXTRA` del
  script y salen justo después de la Guía de estudio. Las que van más allá del
  curso o lo repasan (`microfrontends`, `mcp` y `entrevista-angular`, en ese orden) se
  declaran en `AFTER_BONUS` y salen después del Bonus, antes de la Hoja de atajos: una parte nueva nunca queda debajo de
  ellas. Una página con otro nombre hace fallar el build.
- **Las anclas son las mismas que en GitHub** (`#módulo-8-…`, en minúsculas y
  con acentos), así que los enlaces a secciones funcionan igual en la wiki y
  en el sitio.
- **El buscador no necesita servidor:** MkDocs genera un índice en JSON y la
  búsqueda corre en el navegador.
- **El build es estricto:** si una edición de la wiki deja un enlace o un ancla
  rota, el deploy falla y queda publicada la versión anterior.

### Cuándo se publica

```text
edición en la wiki privada
   │  (GitHub Action)
   ├──► copia a la wiki de este repositorio
   └──► actualiza wiki-ref en main ──► Coolify redespliega el sitio
```


### Bonus de CV/Portfolio Angular

El sitio admite una segunda fuente opcional en `site/portfolio-bonus/`. Esa
carpeta recibe el Markdown revisado y su manifiesto de navegación en un PR.
`prepare_portfolio_bonus()` incorpora las páginas bajo `/portfolio-bonus/`
y coloca el Bonus después del último capítulo numerado, antes de la Hoja de
atajos. Un capítulo nuevo queda antes del Bonus sin editar el menú a mano.

El Bonus se genera en la compilación del sitio. La compilación usa el contenido
revisado incluido en el repositorio y el `wiki-ref` del curso. Si la carpeta
opcional no está presente, se construye el curso con su navegación habitual.

### Versiones fijadas

El `Dockerfile` fija `mkdocs==1.6.1` y `mkdocs-material==9.7.7`. MkDocs 2.0
no es compatible con Material ni con sus plugins, así que antes de subir de
versión hay que revisar en qué quedó esa transición.

### Probar en local

```bash
docker build -t angular-wiki .
docker run --rm -p 8080:80 angular-wiki
# abrir http://localhost:8080/
```
