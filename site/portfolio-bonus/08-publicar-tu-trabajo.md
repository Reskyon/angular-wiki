# Parte 8: Tu propia plataforma para mostrar tu trabajo

Estás aprendiendo Angular, React o Vue, o quieres probar una librería nueva, y
llega el momento de mostrarlo. No siempre puedes abrir tu computadora en una
entrevista o una demo, y un enlace vale más que una captura. Existen servicios como Vercel,
Netlify o GitHub Pages que publican tus pruebas gratis en pocos minutos, y para
empezar son una gran opción. Pero ¿qué pasa si quieres dar un paso más y armar tu
propia plataforma, con tus dominios, tus reglas de seguridad y tu forma de
publicar? Esta parte explica cómo está armada la de este sitio, de punta a punta.

No vamos a explicar cómo se construye tu aplicación de frontend: aquí asumimos
que ya la tienes, y usamos Angular como ejemplo. Lo que sigue explica cómo
publicarla de forma segura y cómo proteger la calidad de lo que se publica.
Aparecen muchas palabras nuevas (registro DNS, proxy inverso, Cloudflare,
Traefik, Nginx, zona, AOP, GitHub App, ruleset, workflow), y cada una se explica
la primera vez que aparece, con un ejemplo. Aquí se usa
[Coolify](https://coolify.io/), un panel de despliegue de código abierto que se
instala en tu propio servidor, pero la idea sirve con cualquier otro panel o
hosting.

**Qué necesitas antes de empezar.** Fuera del proyecto, tres cosas: un dominio
propio, una cuenta gratuita de Cloudflare que administre ese dominio y un
servidor con Docker. Ese servidor suele ser un VPS (*Virtual Private Server*,
una máquina alquilada en la nube con una IP fija), y en él se instala Coolify.
Dentro del proyecto, la aplicación vive en un repositorio privado de GitHub, y
el repositorio tiene que traer lo que el servidor necesita para construirla y
servirla. El `Dockerfile` es la receta: le dice al servidor cómo compilar la
aplicación y cómo dejarla corriendo en un contenedor, sin depender de lo que
tengas instalado en tu máquina. El `nginx.conf` es la configuración del servidor
web que entrega los archivos compilados dentro de ese contenedor. Para la
calidad de la entrega hacen falta además los workflows de `.github/workflows/`,
que comprueban cada cambio, la configuración de Prettier y ESLint
(`.prettierrc` y `eslint.config.mjs`), que fija el formato y las reglas del
código, y un `AGENTS.md` con las reglas del proyecto para los agentes de IA. El
resto (los registros de Cloudflare, el recurso de Coolify y las reglas de GitHub)
no vive en el repositorio: se configura en cada panel, y aquí se explica paso a
paso. Los nombres de servidor y de dominio de los ejemplos son marcadores
(`app.example.com`, `<SERVER_IP>`).

**Sitio publicado:** [janioisacura.com](https://janioisacura.com/en/), con una
vista previa privada para la rama `development`.

**Qué vas a aprender:**

- [Módulo P1](#módulo-p1-el-panorama-de-tu-computadora-a-internet): **El
  panorama.** El camino completo, del código a la pantalla de quien visita, y por
  qué armar tu plataforma en lugar de usar solo Vercel.
- [Módulo P2](#módulo-p2-proxy-proxy-inverso-y-las-tres-piezas): **Proxy, proxy
  inverso y las tres piezas.** Qué es un proxy, por qué aquí se usan proxies
  inversos y qué hace cada uno: Cloudflare, Traefik y Nginx.
- [Módulo P3](#módulo-p3-cloudflare-como-garita-de-seguridad): **Cloudflare como
  garita de seguridad.** Zonas, las IP de Cloudflare, los certificados en las dos
  direcciones, Access y los tokens, contados como el vigilante de un edificio.
- [Módulo P4](#módulo-p4-el-dominio-y-el-dns): **El dominio y el DNS.** Qué es un
  registro, por qué el subdominio usa un registro A y no AAAA, CNAME o TXT, qué
  cambia la «nube naranja» y en qué orden se crea todo.
- [Módulo P5](#módulo-p5-coolify-y-la-github-app-el-despliegue): **Coolify y la
  GitHub App.** Cómo Coolify lee un repositorio privado, crea el recurso y
  publica cada cambio de `main`: la parte de despliegue continuo.
- [Módulo P6](#módulo-p6-la-calidad-de-la-entrega): **La calidad de la entrega.**
  Formato y lint, reglas para los agentes de IA, un ruleset que obliga a pasar el
  CI, PR creados y revisados con IA y una persona al final.

Cada módulo sigue el mismo orden: el problema que resuelve, la decisión tomada en
este sitio, el procedimiento, cómo funciona por dentro, errores comunes y
preguntas de entrevista con su respuesta. Al final, una lista de
[de qué te protege esta configuración](#de-qué-te-protege-esta-configuración) y
un [diagrama del recorrido completo](#el-recorrido-completo-en-un-diagrama)
juntan todas las piezas.

Esta página es una parte de la guía [Cómo se construye este sitio](como-se-construye.md).
La anterior es la [Parte 7: La guía DIY](07-guia-diy.md). Esta es, por ahora, la
última parte.

---

<!-- study-guide:section:publish-p1-overview -->
## Módulo P1: El panorama, de tu computadora a internet

La primera vez que se publica un sitio, a menudo se copian los archivos por FTP
a una carpeta pública. Funciona, pero cada cambio es manual, nada comprueba que
el código funcione y el servidor queda expuesto tal cual. Una plataforma propia
resuelve las tres cosas: publica sola cada cambio aprobado, comprueba el código
antes de aceptarlo y pone capas de seguridad entre internet y tu servidor.

### Por qué no solo Vercel

Vercel, Netlify y GitHub Pages hacen casi todo por ti: conectas el repositorio y
cada push publica una versión nueva. Para una prueba o un proyecto personal son
la opción más rápida, y sus planes gratuitos alcanzan de sobra. Armar tu
plataforma tiene sentido cuando quieres otras cosas:

- **Varias aplicaciones en un mismo servidor**, cada una con su dominio, sin
  depender de los límites de un plan gratuito.
- **Control de la seguridad**: quién puede llegar al servidor, qué paneles
  quedan privados y cómo se verifica cada conexión.
- **Aprender cómo funciona por dentro** lo que esos servicios esconden. Es lo que
  después te preguntan en una entrevista.

El costo es que el mantenimiento pasa a ser tuyo: actualizar el servidor,
renovar credenciales y revisar que todo siga en pie.

### El camino completo

Hay dos caminos que conviene separar desde el principio. El del **código**, que
va de tu computadora al servidor, y el de la **petición**, que va del navegador
de quien visita a tu aplicación:

```
Código:    tu rama ──► PR ──► CI ──► revisión ──► main ──► GitHub App avisa ──► Coolify construye y publica

Petición:  navegador ──► DNS ──► Cloudflare ──► firewall ──► Traefik ──► Nginx ──► tu app de Angular
```

Los módulos siguientes explican primero las piezas del camino de la petición
(los proxies, Cloudflare y el DNS, en ese orden, porque cada una se apoya en la
anterior) y después el camino del código (Coolify y la calidad de la entrega).

### Errores comunes al pensar la plataforma

- **Pensar que publicar es copiar archivos.** Publicar es un proceso: comprobar,
  construir, reemplazar y poder volver atrás si algo falla.
- **Empezar por el servidor.** Primero conviene tener la aplicación con su
  `Dockerfile` funcionando en local. Si no compila en tu máquina, no va a
  compilar en el servidor.
- **Mezclar los dos caminos.** Un error 526 de Cloudflare es del camino de la
  petición, y un check en rojo es del camino del código. Saber en cuál estás
  acorta la búsqueda del problema.

### Preguntas de entrevista sobre el panorama del despliegue

#### 1. ¿Por qué armarías tu propia plataforma si existe Vercel?

**Respuesta:**

Para un proyecto suelto, no la armaría: Vercel es más rápido. La armo cuando
quiero varias aplicaciones con sus dominios en un mismo servidor, control sobre
la seguridad del origen y sobre cómo se publica, y entender lo que esos servicios
hacen por mí. El precio es que el mantenimiento pasa a ser mío.

#### 2. Resume en una frase cómo llega un cambio a producción en tu sitio.

**Respuesta:**

Abro un PR, el CI y una revisión lo comprueban y lo fusiono en `development`, el
ambiente de desarrollo. Cuando el cambio llega a `main`, la GitHub App avisa a
Coolify, que construye la imagen y reemplaza el contenedor.

<!-- /study-guide:section:publish-p1-overview -->

---

<!-- study-guide:section:publish-p2-proxies -->
## Módulo P2: Proxy, proxy inverso y las tres piezas

Entre el navegador de quien visita y tu aplicación hay tres intermediarios:
Cloudflare, Traefik y Nginx. Los tres son proxies, pero no del mismo tipo que el
proxy que quizás conozcas de una oficina. Entender la diferencia evita una
confusión muy común.

### Qué es un proxy y para qué sirve

Un proxy es un intermediario: recibe una petición en nombre de otro y la pasa.
La pregunta clave es **a quién representa**.

- Un **proxy** (*forward proxy*) trabaja para el **cliente**. Sale a internet en
  su nombre, y el sitio de destino ve al proxy, no a la persona. Es el proxy de una
  empresa, que controla qué sitios pueden visitar sus empleados, o una VPN que
  oculta tu ubicación. Oculta al **usuario**.
- Un **proxy inverso** (*reverse proxy*) trabaja para el **servidor**. Recibe a
  quien visita en su nombre y decide a qué servicio interno mandar cada petición.
  Quien visita ve al proxy, no al servidor. Es como la recepción de un edificio.
  Oculta y protege al **servidor**.

```
Proxy:          [Usuario] ──► [Proxy] ──► internet ──► [Sitio]        el sitio ve al proxy
Proxy inverso:  [Usuario] ──► internet ──► [Proxy inverso] ──► [app]  el usuario ve al proxy
```

En esta plataforma, lo que se oculta es el servidor, así que los tres
intermediarios son **proxies inversos**.

### Las tres piezas

**Cloudflare** es la puerta de entrada pública, fuera de tu servidor. Hace de
DNS, de proxy inverso global y de CDN (*Content Delivery Network*, una red de
servidores repartidos por el mundo que guarda copias de tus archivos cerca de
quien visita). Todo el tráfico pasa primero por su red, y ahí se filtran los
ataques, se controla quién entra y se responden desde la caché los archivos que
no cambian.

**Traefik** es el proxy inverso que vive en tu servidor, y Coolify lo instala y
configura por ti. Escucha en los puertos 80 y 443, lee el nombre que se pidió (el
header `Host`) y manda la petición al contenedor de esa aplicación. También pide
y renueva solo el certificado HTTPS de cada dominio a Let's Encrypt. Si conoces el
router de Angular, la idea es parecida: en lugar de mandar una URL a un
componente, manda un dominio a un contenedor.

**Nginx** es el servidor web que corre **dentro** del contenedor de cada
aplicación, y entrega los archivos que generó `ng build`. En una SPA, cuando la
ruta no existe como archivo, devuelve `index.html` para que el router de Angular
la resuelva en el navegador. Este sitio está prerenderizado: cada ruta ya es un
archivo HTML, y Nginx devuelve un 404 real para las que no existen. Si tu
aplicación usa una API con clave, Nginx también puede hacer de proxy inverso en
`/api/` y agregar la clave del lado del servidor, para que nunca llegue al
navegador.

```
[Navegador] ──► [Cloudflare] ──► [Traefik] ──► [Nginx] ──► archivos de Angular
                 en internet      en tu VPS    en el contenedor
                 (todos)          (todas las   (una sola app)
                                   apps)
```

### Cómo funciona por dentro

Cada proxy abre su propia conexión con el siguiente. Cloudflare abre una conexión
HTTPS con Traefik, y Traefik le habla a Nginx por la red interna de Docker, en
HTTP plano, porque ese tramo no sale de la máquina. Una consecuencia práctica: para
Nginx, la petición viene de Traefik, no de quien visita. Si alguna vez necesitas
la IP real (para limitar peticiones por persona, por ejemplo), está en headers
como `CF-Connecting-IP` o `X-Forwarded-For`, y solo hay que creerles cuando vienen
de un proxy conocido.

### Errores comunes con los proxies

- **Decir que Cloudflare «no es un proxy inverso porque oculta al servidor».** Es
  justo al revés: ocultar al servidor es lo que hace un proxy inverso.
- **Olvidar el puerto de Nginx en Coolify.** Traefik manda la petición al puerto
  que declara la aplicación. Si Nginx escucha en el 80 y Coolify dice 3000, el
  sitio responde 502 aunque el contenedor esté sano.
- **Poner la clave de una API en `environment.ts`.** Todo lo que está en el bundle
  lo puede leer cualquiera. La clave va en el proxy del servidor.

### Preguntas de entrevista sobre proxies

#### 1. ¿Qué diferencia hay entre un proxy y un proxy inverso?

**Respuesta:**

A quién representan. El proxy trabaja para el cliente y oculta al usuario frente a
los sitios que visita. El proxy inverso trabaja para el servidor: recibe las
peticiones, oculta qué hay detrás y decide a qué servicio interno mandar cada una.

#### 2. Tienes Cloudflare, Traefik y Nginx. ¿Por qué tres y no uno?

**Respuesta:**

Porque cada uno trabaja en un nivel distinto. Cloudflare protege y acelera en
internet, antes de que la petición llegue a mi servidor. Traefik reparte entre
todas las aplicaciones de ese servidor según el dominio. Nginx sirve los archivos
de una sola aplicación dentro de su contenedor. Sin Cloudflare pierdo la
protección del borde. Sin Traefik, cada aplicación necesitaría su propio puerto
público.

<!-- /study-guide:section:publish-p2-proxies -->

---

<!-- study-guide:section:publish-p3-cloudflare -->
## Módulo P3: Cloudflare como garita de seguridad

Cloudflare se entiende mejor como la seguridad de un edificio de oficinas. Tu
servidor es el edificio, Traefik es la recepción que sabe en qué piso está cada
empresa, y cada contenedor es una oficina. Cloudflare es la empresa de seguridad
que controla quién llega a la puerta. Pero la puerta también necesita su propio
vigilante, porque no todos los que dicen venir de la empresa de seguridad vienen
de verdad.

### Las zonas: la cuenta de tu edificio

Una **zona** es un dominio completo que Cloudflare administra: `example.com`, con
todos sus subdominios, sus registros DNS (las líneas de la libreta de direcciones
que explica el [módulo sobre el DNS](#módulo-p4-el-dominio-y-el-dns), a
continuación) y sus reglas. En la analogía, la zona es
el contrato de tu edificio con la empresa de seguridad. Las reglas de quién puede
entrar, cómo se verifican los certificados y qué paneles quedan privados se
configuran **por zona**. Si tienes tres dominios, tienes tres zonas, y cada una
necesita sus reglas.

### El vigilante y la libreta: el firewall

Llega una persona a la garita y dice: «Hola, trabajo en Cloudflare, vengo a
revisar el piso 4». El vigilante abre su libreta y comprueba que esa persona viene
de una dirección de Cloudflare. Esa libreta es la lista de IP que Cloudflare
publica en `cloudflare.com/ips`, y el vigilante es el **firewall** del servidor:
solo acepta conexiones a los puertos 80 y 443 que vengan de esas IP.

Es un buen primer filtro: quien encontró la IP de tu servidor y quiere entrar
directo, sin pasar por Cloudflare, se queda afuera. Pero tiene un límite. Las IP
de Cloudflare son las mismas para **todos** sus clientes. Alguien con su propia
cuenta de Cloudflare puede crear una zona suya, apuntarla a tu IP, y su tráfico
saldría de una IP de la libreta. Para el vigilante, es «de los nuestros».

### La credencial: los certificados en las dos direcciones

Por eso el vigilante pide algo más: «muéstrame tu credencial». En una conexión
HTTPS hay dos verificaciones posibles, una en cada dirección:

```
Full (strict):  Cloudflare ──"muéstrame tu certificado"──► tu servidor
AOP (mTLS):     Cloudflare ◄──"muéstrame el tuyo"─────────  tu servidor
```

- **Full (strict)** es el modo SSL de la zona en que Cloudflare verifica el
  certificado de **tu servidor**. Así Cloudflare sabe que habla con el edificio
  correcto y no con un impostor. El modo *Full* a secas acepta cualquier
  certificado, incluso uno falso, así que conviene *Full (strict)*.
- **Authenticated Origin Pulls** (AOP) hace lo contrario: **tu servidor** verifica
  el certificado de Cloudflare. Es TLS mutuo (*mTLS*): las dos partes muestran
  credencial. En este sitio lo exige Traefik, que corta toda conexión HTTPS sin
  esa credencial.

AOP tiene dos variantes, y la diferencia es la de tu analogía:

- **Con el certificado global**, la credencial es la de cualquier empleado de
  Cloudflare. Prueba «trabajo en Cloudflare», que la libreta ya decía.
- **Con un certificado propio por zona**, firmado por una autoridad certificadora
  (CA) que creaste tú y que nadie más tiene, la credencial lleva un número de
  legajo que está en **tu** lista. Prueba «vengo por la zona de este edificio». El
  atacante con su propia zona no puede mostrarla.

Este sitio usa la variante por zona. Su costo es que las dos mitades dependen una
de la otra: si la credencial vence o se apaga en una zona, Traefik rechaza a
Cloudflare y todos los sitios de esa zona dejan de responder. Hay que anotar la
fecha de vencimiento y vigilarla. Por la misma razón, la credencial se activa en
la zona **antes** de crear el primer subdominio, como explica el módulo
siguiente.

### Access: la recepción con lista de invitados

Algunos pisos no son para el público: el panel de Coolify o la vista previa de
`development`. Para esos está **Cloudflare Access**, un control que pide iniciar
sesión **antes** de dejar pasar la petición. Quien no está en la lista de
invitados ve la pantalla de login de Access, nunca la aplicación.

Access vive en el borde de Cloudflare, no en tu servidor, y es una regla de tu
zona. Por eso la credencial por zona importa: quien llega por la zona de otra
cuenta nunca pasó por tu Access. Una segunda defensa posible es que el servidor
valide el JWT (un pase firmado) que Access agrega en el header
`Cf-Access-Jwt-Assertion` a cada petición que dejó pasar.

### Los tokens: llaves para programas

Una persona entra a Access con su correo y un código. Un programa no puede hacer
eso, así que usa una llave. En esta plataforma aparecen dos clases:

- **Service tokens de Access.** Un par de headers (`CF-Access-Client-Id` y
  `CF-Access-Client-Secret`) que dejan pasar a un programa por una sola puerta,
  por ejemplo un workflow que le pide a Coolify un despliegue. Cada uno abre una
  puerta, vence y se revoca sin afectar a los demás.
- **Tokens de la API de Cloudflare.** Permiten cambiar la configuración de una
  cuenta o zona desde un script. Se crean con el permiso mínimo, para una sola
  tarea, y se borran al terminar. Por ejemplo, un token que solo puede editar los
  certificados, para activar AOP.

Ninguno de estos valores va en el repositorio ni en la wiki: se guardan como
secretos en el servicio que los usa.

### Lo demás que filtra Cloudflare

En el borde, antes de llegar a tu servidor, Cloudflare también absorbe los
ataques de denegación de servicio distribuidos (DDoS, miles de máquinas
saturando un sitio), aplica reglas de límite de peticiones por IP (*rate
limiting*) y, en los planes pagos, un WAF (*Web Application Firewall*) que mira
el contenido de cada petición. El plan gratuito incluye la protección DDoS y una
regla de límite de peticiones.

### Errores comunes con Cloudflare

- **Creer que Cloudflare protege el servidor.** Protege el camino que pasa por
  Cloudflare. El servidor se protege aparte: firewall, credencial por zona o un
  túnel.
- **Confundir Full (strict) con AOP.** Full (strict) verifica al servidor. AOP
  verifica a Cloudflare. Uno no implica el otro.
- **Encender el AOP global y darlo por resuelto.** Solo prueba que la petición
  viene de Cloudflare, de cualquier cuenta.
- **Dejar el modo SSL en automático.** Cloudflare puede elegir *Full* sin
  verificar, y nadie se entera.

### Preguntas de entrevista sobre Cloudflare

#### 1. Tu servidor solo acepta las IP de Cloudflare. ¿Está protegido contra quien se salta tu Access?

**Respuesta:**

No del todo. Las IP de Cloudflare las comparten todos sus clientes, así que alguien
con su propia zona apuntada a mi IP pasa el firewall sin pasar por mi Access. Lo
cierro con Authenticated Origin Pulls con un certificado propio de mi zona,
validando en el origen el JWT de Access, o con un túnel que no deja puertos
abiertos.

#### 2. ¿Qué diferencia hay entre Full (strict) y Authenticated Origin Pulls?

**Respuesta:**

La dirección. Con Full (strict), Cloudflare verifica el certificado de mi servidor.
Con AOP, mi servidor verifica el certificado de Cloudflare. Para que el servidor
rechace a quien no sea Cloudflare hace falta AOP, configurado en los dos lados.

#### 3. ¿Cómo hace un programa para pasar por Cloudflare Access?

**Respuesta:**

Con un service token: dos headers que funcionan como llave para una sola
aplicación de Access. Se crea con vencimiento, se guarda como secreto en el
servicio que lo usa y se revoca sin tocar las demás llaves.

<!-- /study-guide:section:publish-p3-cloudflare -->

---

<!-- study-guide:section:publish-p4-dns -->
## Módulo P4: El dominio y el DNS

Tienes el dominio `example.com` y quieres que `app.example.com` muestre tu
aplicación. El navegador no sabe dónde está ese nombre: necesita una dirección
IP, el número que identifica a una máquina en internet. El DNS (*Domain Name
System*) es la libreta de direcciones que traduce nombres a números. En este
caso, el número es la IP de tu servidor o VPS.

### Qué es un registro

Un registro DNS es una línea de esa libreta. Dice: «para este nombre, la
dirección es esta». Cada registro tiene un **tipo**, que indica qué clase de
respuesta guarda:

| Tipo | Qué guarda | Ejemplo |
| --- | --- | --- |
| **A** | Una dirección IPv4 (cuatro números) | `app` → `<SERVER_IP>` |
| **AAAA** | Una dirección IPv6 (la versión nueva, más larga) | `app` → `2001:db8::1` |
| **CNAME** | Otro nombre: «pregúntale a ese» | `www` → `example.com` |
| **TXT** | Texto libre, para verificaciones | La prueba de que el dominio es tuyo para Google o Let's Encrypt |
| **MX** | El servidor que recibe el correo del dominio | `example.com` → el servidor de correo |
| **CAA** | Qué autoridades pueden emitir certificados para el dominio | Solo Let's Encrypt y las de Cloudflare |

Las cuatro letras de AAAA no son un error: el nombre dice que la dirección es
cuatro veces más larga que la de un registro A.

### La decisión: un registro A con proxy

Cada subdominio de este sitio es un **registro A que apunta a la IPv4 del
servidor, con el proxy de Cloudflare activado** (la nube naranja del panel).

- **A y no CNAME**, porque el subdominio apunta a una máquina con una IP fija, no
  a otro nombre. Un CNAME tiene sentido cuando el destino es un nombre que
  administra otro, como el que te da Vercel para tu proyecto.
- **A y no AAAA**, porque con el proxy activado Cloudflare atiende a quien visita
  tanto por IPv4 como por IPv6, aunque tu servidor solo tenga el registro A. Si
  tu servidor tiene IPv6 y quieres que Cloudflare le hable por esa vía, puedes
  agregar también el AAAA: no se excluyen.
- **No TXT**, porque un TXT no lleva a ningún lado: solo guarda texto que alguien
  lee para comprobar algo. Por ejemplo, Let's Encrypt puede pedirte un TXT en
  `_acme-challenge.app.example.com` para probar que el dominio es tuyo.

### Qué cambia la nube naranja

Cuando agregas un registro A, AAAA o CNAME en el panel de Cloudflare, el
formulario muestra un interruptor llamado *Proxy status*, con el dibujo de una
nube. Encendido, la nube es naranja y dice *Proxied*: el tráfico pasa por
Cloudflare. Apagado, la nube es gris y dice *DNS only*: Cloudflare solo responde
la dirección, como cualquier otro DNS. El mismo dibujo aparece en la lista de
registros, así que de un vistazo se ve cuáles pasan por Cloudflare.

Sin el proxy (nube gris), el DNS responde con la IP real de tu servidor, y
cualquiera puede hablarle directamente. Con el proxy (nube naranja), el DNS
responde con una IP de Cloudflare. Quien visita habla con Cloudflare, y
Cloudflare habla con tu servidor:

```
Nube gris:     app.example.com ──► <SERVER_IP>        quien visita ve tu servidor
Nube naranja:  app.example.com ──► IP de Cloudflare   quien visita ve a Cloudflare
```

Por eso todo registro que apunta al servidor va con proxy. Con uno solo sin
proxy, tu IP queda publicada en el DNS, y quien la encuentre puede saltarse todo
lo que Cloudflare filtra.

### El orden importa: primero la credencial, después el registro

En el [módulo sobre Cloudflare como garita](#módulo-p3-cloudflare-como-garita-de-seguridad)
viste que el servidor puede exigirle a Cloudflare una credencial propia de tu
zona (AOP por zona) y cortar toda conexión que no la traiga. Esa credencial la
presenta Cloudflare solo si la zona la tiene activada. Y el registro con proxy es
lo que hace que Cloudflare empiece a llevar visitas a tu servidor.

Pasa lo mismo que en el código cuando usas una variable antes de declararla. Si
creas el registro con proxy en una zona que todavía no tiene AOP, Cloudflare
llega al servidor sin credencial, Traefik corta la conexión y quien visita ve un
error de Cloudflare (520 o 525) en lugar de tu sitio. Y si después apagas AOP o la
credencial vence, pasa lo mismo con **todos** los sitios de esa zona a la vez.

Por eso el orden es:

1. Activar AOP en la zona: subir el certificado de cliente y encender la opción
   por zona.
2. Crear el registro con proxy.
3. Crear el recurso en Coolify con ese dominio (lo explica el módulo siguiente).

Si tu servidor no exige la credencial de Cloudflare, el primer paso no hace falta
y el orden de los otros dos no rompe nada. Pero conviene decidirlo antes del
primer registro: activar AOP después obliga a hacerlo en todas las zonas que ya
apuntan al servidor al mismo tiempo, o alguna se cae.

### Cómo se crea el subdominio

1. Si el servidor exige la credencial por zona, comprueba que la zona ya la tiene
   activada (*SSL/TLS → Origin Server → Authenticated Origin Pulls*).
2. En Cloudflare, abre la zona del dominio y entra en *DNS → Records*.
3. Agrega un registro de tipo **A**, nombre `app`, contenido `<SERVER_IP>`.
4. Deja el proxy activado (nube naranja) y guarda.
5. Comprueba que el nombre responde con una IP de Cloudflare y no con la tuya:
   `nslookup app.example.com`.

### Errores comunes con el DNS

- **Crear el registro con la nube gris «para probar».** La IP queda en el DNS
  público y en los historiales que guardan algunos servicios.
- **Crear el registro antes de activar AOP en la zona.** El servidor rechaza a
  Cloudflare y el sitio responde con un error de Cloudflare.
- **Usar CNAME hacia una IP.** Un CNAME solo apunta a nombres. Para una IP va un A
  o un AAAA.
- **Esperar que el cambio sea instantáneo en todos lados.** Las respuestas del DNS
  se guardan un tiempo en caché (el TTL). Un cambio puede tardar unos minutos en
  verse.

### Preguntas de entrevista sobre el DNS

#### 1. ¿Qué diferencia hay entre un registro A y un CNAME?

**Respuesta:**

El A responde con una dirección IPv4. El CNAME responde con otro nombre, y el
navegador tiene que volver a preguntar por ese nombre. Uso A cuando el destino es
mi servidor, con su IP fija, y CNAME cuando el destino es un nombre que administra
otro, como el de un hosting.

#### 2. ¿Para qué sirve un registro TXT si no apunta a ningún lado?

**Respuesta:**

Para demostrar algo. Un servicio te pide que publiques un texto en tu DNS, lo lee
y así comprueba que controlas el dominio. Lo usan Let's Encrypt, los proveedores
de correo y las herramientas de búsqueda.

#### 3. ¿Por qué todos los registros del servidor llevan el proxy de Cloudflare?

**Respuesta:**

Porque con el proxy el DNS responde con una IP de Cloudflare y la del servidor
no aparece en ningún lado. Basta un registro sin proxy para publicar la IP real, y
con ella cualquiera puede ir directo al servidor y saltarse los filtros de
Cloudflare.

<!-- /study-guide:section:publish-p4-dns -->

---

<!-- study-guide:section:publish-p5-coolify -->
## Módulo P5: Coolify y la GitHub App, el despliegue

Ya hay un dominio que apunta al servidor y capas que lo protegen. Falta lo
principal: que el código del repositorio llegue al servidor como una aplicación
en marcha, y que cada cambio aprobado se publique solo. Esa es la parte de
despliegue (CD) de la plataforma, y en este sitio la hace Coolify.

### Qué es Coolify

Coolify es un panel de código abierto que se instala en tu propio servidor y hace
lo que hacen Vercel o Netlify: clona el repositorio, construye la aplicación, la
pone en marcha en un contenedor de Docker y la publica en su dominio. También
instala Traefik y le dice qué dominio va a qué contenedor. La diferencia con un
servicio administrado es que el panel corre en tu máquina, así que el panel
también hay que protegerlo: en este sitio solo se abre detrás de Cloudflare
Access.

### La GitHub App: la llave del repositorio privado

El repositorio es privado, así que Coolify necesita permiso para leerlo. Ese
permiso es una **GitHub App**: una aplicación registrada en tu cuenta u
organización de GitHub, con permisos acotados (leer el código de los repositorios
que elijas) y un **webhook**, una llamada HTTP que GitHub hace sola cuando pasa
algo, como un push.

Se crea desde Coolify:

1. En Coolify, entra en *Sources* y agrega una **GitHub App**.
2. Coolify arma los datos de la aplicación y te lleva a GitHub para registrarla
   en tu cuenta u organización.
3. En GitHub, **instala** la aplicación y elige solo los repositorios que Coolify
   tiene que leer.
4. De vuelta en Coolify, la fuente aparece conectada y sus repositorios ya se
   pueden elegir al crear un recurso.

El webhook tiene que poder llegar a Coolify desde internet. Si el panel está
detrás de Access, GitHub no puede iniciar sesión: hace falta una dirección pública
que deje pasar **solo** la ruta del webhook y rechace todo lo demás. En este
sitio es un subdominio propio, con una regla de Traefik que abre únicamente esa
ruta.

### Crear el recurso

Con la fuente conectada, la aplicación se crea en pocos campos. Casi todos los
errores vienen de dejar uno con su valor por defecto:

| Campo en Coolify | Valor | Por qué |
| --- | --- | --- |
| Fuente y repositorio | La GitHub App y el repositorio privado | Es la llave del paso anterior |
| Rama | `main` para producción, `development` para la vista previa | Cada push a esa rama redespliega |
| *Build pack* | **Dockerfile** | Usa tu `Dockerfile` y fija la versión de Node, en lugar de adivinar |
| *Ports Exposes* | **80** | El puerto de Nginx dentro del contenedor. Con el 3000 que propone Coolify, el sitio da 502 |
| Dominio | `https://app.example.com`, **con** `https://` | Con `http://`, Coolify no pide certificado y Cloudflare, en Full (strict), responde 526 |

El `Dockerfile` de este sitio tiene dos etapas: una con Node, que instala y
compila, y otra con Nginx, que solo copia el resultado y lo sirve. La imagen final
no lleva Node ni el código fuente, solo los archivos compilados.

### Qué pasa en cada push a main

```
push a main
    │
    ▼
GitHub avisa por el webhook de la GitHub App
    │
    ▼
Coolify clona el repositorio y construye la imagen con el Dockerfile
    │ falla ──► descarta la versión nueva, la anterior sigue en línea
    ▼
arranca el contenedor nuevo ──► Traefik le pasa el tráfico ──► se apaga el viejo
```

La rama `development` tiene su propio recurso, con el mismo mecanismo, en un
subdominio de vista previa protegido con Access. Así se revisa el sitio publicado
antes de promoverlo a `main`.

Un detalle importante: **Coolify no espera al CI**. Publica lo que llega a la
rama. Lo que protege la producción es que a `main` solo se llega por un PR con los
checks en verde, y eso lo garantiza el ruleset del
[módulo sobre la calidad de la entrega](#módulo-p6-la-calidad-de-la-entrega). Por
eso, técnicamente, Coolify hace despliegue continuo (publica solo cada cambio de
`main`), pero el flujo completo funciona como entrega continua: el paso humano es
fusionar la promoción.

### Errores comunes con Coolify

- **Usar el *build pack* automático.** Puede instalar una versión de Node más
  vieja que la que pide tu Angular, y el build se corta.
- **Escribir el dominio sin `https://`.** El sitio queda sin certificado y
  Cloudflare responde 526.
- **Dar a la GitHub App acceso a todos los repositorios.** Basta con los que
  Coolify publica.
- **Dejar el webhook detrás de Access.** GitHub no puede iniciar sesión, los
  pushes no llegan y nada se redespliega, sin ningún error visible.

### Preguntas de entrevista sobre el despliegue

#### 1. ¿Cómo lee Coolify un repositorio privado?

**Respuesta:**

Con una GitHub App instalada en la organización, con permiso de lectura solo sobre
los repositorios que publica. La misma aplicación tiene un webhook: cuando hay un
push, GitHub avisa a Coolify y empieza el despliegue.

#### 2. ¿Qué pasa si el build falla en el servidor?

**Respuesta:**

Coolify descarta la versión nueva y la anterior sigue en línea. El sitio no se
cae, pero el cambio no se publica hasta corregir el error y volver a desplegar.

#### 3. ¿Tu CI frena una publicación rota?

**Respuesta:**

No directamente: Coolify publica lo que llega a `main` sin mirar el CI. Lo que la
frena es el ruleset: a `main` solo se llega por un PR, y el PR no se puede
fusionar sin el check de pruebas en verde.

<!-- /study-guide:section:publish-p5-coolify -->

---

<!-- study-guide:section:publish-p6-quality -->
## Módulo P6: La calidad de la entrega

Ya tienes una aplicación desplegada y segura, y cada cambio de `main` se publica
solo. Eso también significa que un error llega a producción igual de rápido. Este
módulo explica las capas que comprueban el código antes de que llegue a `main`,
sobre todo cuando parte de ese código lo escribe un agente de IA. Cada capa hace
algo que la anterior no puede:

```
Reglas para       Formato y lint     CI obligatorio       Revisión con IA     Revisión humana
los agentes  ──►  en tu máquina ──►  en cada PR      ──►  en el PR       ──►  y auditoría
(guía)            (feedback rápido)  (bloquea el merge)   (segunda mirada)    (criterio)
```

### Formato y lint: las reglas que se comprueban solas

**Prettier** formatea el código siempre igual: comillas, sangría, saltos de
línea. Así una revisión discute ideas y no espacios. **ESLint** revisa reglas del
código, como prohibir el punto y coma o un patrón que el equipo decidió no usar.
En este repositorio, `npm run format` aplica Prettier y `npm run lint` corre
ESLint. El CI corre el lint en cada PR. Prettier todavía se aplica a mano.

### Reglas para los agentes: una sola fuente de verdad

Un agente de IA escribe mejor código cuando conoce las reglas del proyecto. Esas
reglas van en un archivo del repositorio que el agente lee al empezar:
`AGENTS.md`. Si trabajas con más de un agente, como Claude Code y Codex, no
conviene tener un archivo distinto para cada uno: se contradicen con el tiempo.
Lo que funciona es una sola fuente, `AGENTS.md`, y un puntero para el agente que
busca otro nombre: el `CLAUDE.md` de este repositorio solo contiene `@AGENTS.md`.

Herramientas como [graphify](https://github.com/Graphify-Labs/graphify), que
convierte el repositorio en un grafo de relaciones que el agente puede consultar,
le dan más contexto sin leer todo el código. Otras, como la skill `ponytail`, le
piden la solución más chica que resuelve la tarea, para que no agregue código que
nadie pidió.

Una instrucción escrita es una guía, no una garantía: el agente puede saltársela
en una tarea larga. Por eso las reglas importantes también se comprueban con
lint y con el CI.

### El ruleset: la regla que no se puede saltar

Un **ruleset** es un conjunto de reglas de GitHub para una rama. Dice «a `main`
no se llega de cualquier manera». En este repositorio, las ramas `main` y
`development` tienen estas reglas:

- **No se puede empujar directo:** todo cambio entra por un PR.
- **No se puede borrar la rama ni reescribir su historia** (*force push*).
- **Los comentarios de revisión tienen que estar resueltos** antes de fusionar.
- **Los checks obligatorios tienen que estar en verde:** `test` en las dos ramas,
  y en `main` también `verify-source-branch`, que comprueba que el PR venga de
  `development`, `release/*` o `hotfix/*`.

Se configura en *Settings → Rules → Rulesets → New branch ruleset*: se eligen las
ramas, se marca *Require a pull request before merging* y *Require status checks
to pass*, y se agregan los checks por su nombre. Un detalle: un check obligatorio
que ningún workflow produce deja los PR esperando para siempre. Conviene que el
workflow corra al menos una vez antes de exigirlo.

### El CI: workflows, jobs y steps

Los checks los produce **GitHub Actions**, el servicio de GitHub que ejecuta
tareas automáticas cuando pasa algo en el repositorio. Cada tarea se describe en
un **workflow**, un archivo YAML dentro de `.github/workflows/`. Cada PR dispara
los workflows que escuchan ese evento, y cada uno corre por su cuenta:

```
tests.yml (workflow)
└── job: test            ← una máquina virtual, aparece como el check "test"
    ├── step: checkout
    ├── step: setup-node
    ├── step: npm ci
    ├── step: npm test
    ├── step: npm run lint
    └── step: npm run build
```

Los workflows corren en paralelo, los jobs de un workflow también (salvo que uno
declare `needs`), y los steps de un job siempre van en orden. En este repositorio,
`tests.yml` y `security-scan.yml` corren en cada PR, y `branch-flow.yml` en cada
PR a `main`. Esto es la integración continua (CI): cada cambio se comprueba antes
de entrar. Que el check `test` sea obligatorio es lo que la convierte en un
bloqueo y no en un aviso.

### PR creados y revisados con IA

Un agente como Claude Code o Codex puede hacer el trabajo repetitivo de un PR:
crear la rama, escribir el commit, subirla y abrir el PR con una descripción que
explica qué cambia y por qué. Otro agente puede revisarlo antes que una persona,
con herramientas como la revisión de código de GitHub Copilot o un agente que lee
el diff y deja comentarios en el PR. La revisión con IA no reemplaza a la humana:
es una segunda mirada que encuentra lo mecánico (un caso borde, una prueba que
falta, un secreto en un log) para que la persona se concentre en el diseño.

Si repites el mismo proceso muchas veces, conviene escribirlo como una **skill**:
una receta con los pasos, las reglas y los comandos que el agente sigue cada vez.
Por ejemplo, una para crear un PR completo y otra para auditarlo antes del merge.
Guárdalas en un repositorio propio, aparte de los proyectos, bien documentadas, y
reutilízalas en todos tus repositorios.

### Documentar cada proceso

La misma idea vale para las personas. Documentar en una wiki cómo se despliega,
cómo se renueva una credencial o qué hacer cuando el sitio no responde es una
práctica que tu yo del futuro te va a agradecer, y también tu equipo, si trabajas
con otros. La regla es documentar **sin secretos**: los nombres de las cosas y los
pasos, nunca las IP reales, las claves ni los tokens. Esta guía es un ejemplo: la
configuración real vive en una wiki privada, y aquí solo aparecen marcadores.

### La revisión humana: la última capa

Al final hay una persona. Revisa el PR con lo que una máquina no puede juzgar: si
el diseño es razonable, si los nombres se entienden y si el cambio resuelve el
problema correcto. También audita mientras el código se escribe, no solo al
final: pide explicaciones al agente, rechaza lo que no entiende y corre las
pruebas por su cuenta. Y es quien fusiona el PR de promoción a `main`.

### Errores comunes en la calidad de la entrega

- **Confiar solo en `AGENTS.md`.** Una instrucción escrita se puede ignorar. Lo
  importante también va en el lint y en el CI.
- **Tener un CI que falla pero no bloquea.** Sin el ruleset, el PR muestra la cruz
  roja y se puede fusionar igual.
- **Un archivo de reglas por agente.** `CLAUDE.md` y `AGENTS.md` con reglas
  distintas terminan contradiciéndose. Una fuente y un puntero.
- **Documentar con secretos.** Una wiki con una IP o un token deja de ser
  documentación y pasa a ser una filtración.

### Preguntas de entrevista sobre la calidad de la entrega

#### 1. ¿Cómo garantizas la calidad de lo que publica un equipo que usa IA?

**Respuesta:**

Con capas. Las reglas del proyecto en `AGENTS.md` guían al agente. Prettier y el
lint comprueban el formato y las reglas en cada máquina. Un CI obligatorio corre
pruebas, lint y build en cada PR, y un ruleset impide fusionar sin el check en
verde. Una revisión con IA busca lo mecánico, y una persona revisa el diseño y
decide.

#### 2. Trabajas con Claude Code y Codex en el mismo repositorio. ¿Dónde pones las reglas?

**Respuesta:**

En un solo archivo, `AGENTS.md`, que los dos leen. Para el agente que busca otro
nombre, un puntero: `CLAUDE.md` con `@AGENTS.md`. Así hay una sola fuente de
verdad y no dos copias que se separan.

#### 3. Tu workflow de pruebas pasa, pero el PR se puede fusionar aunque falle. ¿Qué falta?

**Respuesta:**

Marcar su check como obligatorio en un ruleset de la rama. Sin eso, el CI avisa
pero no bloquea.

<!-- /study-guide:section:publish-p6-quality -->

---

<!-- study-guide:section:publish-protections -->
## De qué te protege esta configuración

Cada pieza cierra una puerta concreta. Esta es la lista, con la pieza que la
cierra:

| Riesgo | Qué lo frena |
| --- | --- |
| Que alguien encuentre la IP de tu servidor en el DNS | El registro con proxy: el DNS responde con una IP de Cloudflare |
| Que alguien que sí conoce la IP le hable directo al servidor | El firewall, que solo acepta las IP de Cloudflare |
| Que otra cuenta de Cloudflare apunte su zona a tu servidor y se salte tus reglas | AOP con certificado propio de tu zona |
| Que alguien se haga pasar por tu servidor frente a Cloudflare | Full (strict), que verifica el certificado del origen |
| Que alguien lea o modifique el tráfico en el camino | HTTPS en los dos tramos: navegador–Cloudflare y Cloudflare–servidor |
| Una avalancha de tráfico que intenta tirar el sitio (DDoS) | La red de Cloudflare, que la absorbe antes de que llegue al servidor |
| Que un desconocido entre al panel de Coolify o a la vista previa | Cloudflare Access, que pide iniciar sesión antes de dejar pasar |
| Que se publique código que no compila o rompe las pruebas | El CI obligatorio y el ruleset, que impiden fusionar sin el check en verde |
| Que un cambio llegue a producción sin pasar por revisión | El ruleset: a `main` solo se llega por un PR desde `development`, `release/*` o `hotfix/*` |
| Que un build roto deje el sitio caído | Coolify, que conserva la versión anterior si el build falla |
| Que una clave de API quede a la vista en el navegador | El proxy de Nginx en el servidor, que agrega la clave fuera del bundle |
| Que un secreto termine publicado | Los secretos viven en cada panel, nunca en el repositorio ni en la wiki |

Lo que **no** cubre: los errores dentro de tu propia aplicación (una ruta del
backend sin autenticación, un dato sin validar), una cuenta de GitHub o de
Cloudflare sin segundo factor de autenticación, ni un servidor que nadie
actualiza. Esas puertas se cierran aparte: con revisión del código, con 2FA en
cada cuenta y con mantenimiento periódico del servidor.

<!-- /study-guide:section:publish-protections -->

---

<!-- study-guide:section:publish-full-diagram -->
## El recorrido completo en un diagrama

Con todas las piezas, la plataforma queda así. Arriba, el camino del código.
Abajo, el camino de cada visita:

```
CAMINO DEL CÓDIGO

  Tú + agente de IA (AGENTS.md, Prettier, ESLint)
        │ rama de trabajo
        ▼
  PR a development ──► CI: tests.yml, security-scan.yml ──► revisión con IA ──► revisión humana
        │ ruleset: sin check verde no se fusiona
        ▼
  development ──► Coolify ──► vista previa (detrás de Access)
        │ PR de promoción ──► CI + branch-flow.yml ──► tú fusionas
        ▼
  main ──► webhook de la GitHub App ──► Coolify construye el Dockerfile ──► contenedor nuevo


CAMINO DE LA VISITA

  navegador
        │ DNS: registro A con proxy ──► responde una IP de Cloudflare
        ▼
  Cloudflare (zona): TLS, DDoS, límite de peticiones, Access, caché
        │ Full (strict): Cloudflare verifica al servidor
        ▼
  firewall del servidor: solo IP de Cloudflare
        │ AOP por zona: el servidor verifica a Cloudflare
        ▼
  Traefik: elige el contenedor según el dominio
        ▼
  Nginx: entrega los archivos de Angular
```

El resultado es una aplicación desplegada y segura que puede crecer: agregar otra
aplicación es un registro DNS y un recurso en Coolify. Y la calidad de lo que se
publica no depende de que nadie se acuerde de nada: las reglas guían, el lint y el
CI comprueban, el ruleset bloquea y una persona decide.

<!-- /study-guide:section:publish-full-diagram -->
