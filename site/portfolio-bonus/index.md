# Bonus: CV/Portfolio Angular

Esta wiki te ayuda a entender y mantener el portfolio y CV de Janio Isacura. También puedes usarlo como ejemplo para [construir tu propio portfolio con Angular y una plantilla](como-se-construye.md). El sitio tiene ocho secciones, con Contacto al final, y se publica en inglés y español.

La infraestructura compartida de Reskyon (servidor, Coolify, Cloudflare, GitHub y monitoreo) se documenta una sola vez, en la [wiki de infraestructura](https://github.com/Reskyon/infra/wiki); esta wiki cubre el portfolio, su CV y la preparación de entrevistas de Janio.

## Es mi primera vez en el proyecto

1. Abre [Experiencia en español](https://janioisacura.com/es/#experience) y fíjate en el nombre de Reskyon, sus fechas y sus descripciones.
2. En [Empieza por Experiencia](learn-experience.md) sigue ese dato desde el YAML hasta la página. Verás cómo añadir un campo, investigar una fecha inválida y comparar las dos listas de idiomas, con los casos resueltos.
3. Sigue el [recorrido para aprender el sitio](learn-the-site.md) cuando quieras entender cómo encajan las rutas, la galería, la navegación y la publicación. El recorrido deja los comandos y resultados a la vista para que puedas leerlo a tu ritmo.

## Necesito cambiar algo

Abre [Tareas y diagnóstico de fallos](maintenance.md). Puedes entrar por una acción, como actualizar un CV, o por un síntoma, como «mi cambio en YAML no aparece».

## Quiero explicar cómo funciona

Abre el [Guion para presentar el sitio](showcase.md). Cada parada indica qué enseñar en pantalla, qué archivo abrir y qué parte de la explicación puedes demostrar.

## Referencia técnica e historia del sitio

### Cómo construir tu portfolio y CV con Angular usando una plantilla

Tienes una plantilla que te gusta y quieres convertirla en un sitio que muestre tu experiencia, tus proyectos y tu CV. ¿Por dónde empiezas? [Cómo se construye este sitio](como-se-construye.md) recorre un caso real en ocho partes. Verás cómo preparar la marca y las imágenes, adaptar los estilos, convertir las secciones en componentes de Angular y añadir animaciones, una galería, metadatos para compartir el sitio y una guía corta en dos idiomas. La última parte explica cómo publicarlo en tu propia plataforma, de forma segura y con controles de calidad en cada entrega. Puedes seguir el recorrido con otra plantilla y aprovechar las decisiones que encajen con tu proyecto. Si prefieres empezar por una versión corta, el sitio tiene su propia [guía DIY](https://janioisacura.com/es/diy): seis pasos, en inglés y en español, que terminan enlazando a esta guía completa.

### Referencias de este sitio

- [Arquitectura](arquitectura.md) explica cómo se conectan el contenido, Angular y la publicación estática.
- [Plantilla Portify](plantilla-portify.md), [secciones y contenido](secciones-y-contenido.md), [estilos y animaciones](estilos-y-animaciones.md) y [personalización](personalizacion.md) documentan la plantilla que usamos aquí y cómo la adaptamos al portfolio.

## Licencia

Portify se compró en ThemeForest con licencia *Regular*: vale para un solo sitio final y no permite redistribuir el código fuente. La guía pública explica la adaptación de la plantilla al portfolio.
