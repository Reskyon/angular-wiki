# Parte 8: Tu propia plataforma para mostrar tu trabajo

Tu aplicación ya funciona en tu computadora. Vamos a publicarla en https://app.example.com y actualizarla desde GitHub. Primero probaremos el contenedor, después protegeremos el proceso de entrega, conectaremos Coolify, configuraremos el dominio y los certificados, y comprobaremos el resultado público. Cada paso se apoya en el anterior. El ejemplo usa el portfolio Angular estático de la primera guía; los nombres de dominio y servidor son marcadores.

**Proyecto de ejemplo:** una aplicación Angular estática llamada my-portfolio; sus fuentes y rutas se construyen en la [guía DIY](https://janioisacura.com/es/diy). Los comandos de esta parte se ejecutan en su raíz salvo que se indique otra carpeta. Este ejercicio usa un servidor dedicado y una sola zona; no cambia una infraestructura compartida existente.

**Sitio publicado:** [janioisacura.com](https://janioisacura.com/es/) utiliza estas clases de herramientas. La configuración didáctica de certificados que sigue es un ejemplo autocontenido; no es una transcripción de su infraestructura privada.

**Qué vas a aprender:**

- [Módulo P1](#módulo-p1-comprueba-el-punto-de-partida-y-el-resultado-que-buscamos): **Comprueba el punto de partida y el resultado que buscamos.** Requisitos comprobados, panel privado y ejercicio de una sola zona.
- [Módulo P2](#módulo-p2-construye-y-prueba-el-contenedor-en-tu-computadora): **Construye y prueba el contenedor en tu computadora.** Dockerfile, rutas estáticas y exclusión de archivos privados.
- [Módulo P3](#módulo-p3-exige-comprobaciones-antes-de-permitir-una-publicación): **Exige comprobaciones antes de permitir una publicación.** Pruebas reales y un check obligatorio antes de publicar.
- [Módulo P4](#módulo-p4-conecta-el-repositorio-y-crea-el-recurso-de-aplicación): **Conecta el repositorio y crea el recurso de aplicación.** Permisos limitados, el recurso y su puerto interno.
- [Módulo P5](#módulo-p5-configura-el-dominio-y-https-en-las-dos-conexiones): **Configura el dominio y HTTPS en las dos conexiones.** Registros con proxy, certificado de origen y Full (strict).
- [Módulo P6](#módulo-p6-autentica-a-cloudflare-en-el-origen-y-limita-el-firewall): **Autentica a Cloudflare en el origen y limita el firewall.** AOP por zona, verificación del cliente y puertos públicos restringidos.
- [Módulo P7](#módulo-p7-protege-el-panel-y-expón-solo-el-webhook-de-github): **Protege el panel y expón solo el webhook de GitHub.** Política del panel y webhook firmado sin exponer el dashboard.
- [Módulo P8](#módulo-p8-publica-un-cambio-y-prueba-el-proceso-completo): **Publica un cambio y prueba el proceso completo.** Comprobar commit, contenido público, fallos y recuperación.

Cada módulo parte de lo que ya funciona, introduce el siguiente problema, incluye los archivos o la configuración y termina con una comprobación. Las preguntas de repaso están al final del recorrido.

Esta parte pertenece a [Cómo se construye este sitio](como-se-construye.md). La anterior es [La guía DIY](07-guia-diy.md).

---

<!-- study-guide:section:publish-p1-overview -->
## Módulo P1: Comprueba el punto de partida y el resultado que buscamos

Este tutorial comienza con una aplicación que puedes compilar. Si seguiste la [guía de Angular](https://janioisacura.com/es/diy), usa esa misma carpeta `my-portfolio`. Para otra aplicación, adapta primero la ruta del resultado y el comando de pruebas.

Necesitas Git, Node, Docker funcionando en tu computadora, un repositorio de GitHub con el código y package-lock.json, un dominio cuyos nameservers ya apunten a Cloudflare y un servidor Linux con Coolify instalado. Un VPS es una máquina virtual alquilada; su mantenimiento también exige tiempo y presupuesto.

Usa un servidor de pruebas dedicado y una sola zona Cloudflare para este ejercicio. Exigiremos certificados de cliente en su proxy. No apliques esta política global a un servidor compartido sin preparar cada zona: allí hace falta planificar la migración por separado.

Si no tienes Coolify, completa primero su [instalación autogestionada](https://coolify.io/docs/start-with-self-hosted) y crea el administrador inicial. Mantén fuera del acceso público los puertos 8000, 6001, 6002 y el panel de Traefik. Hasta proteger el dominio del panel, ábrelo mediante un túnel SSH:

~~~bash
ssh -N -L 8000:127.0.0.1:8000 <SSH_USER>@<SERVER_IP>
~~~

Sustituye los marcadores entre ángulos antes de ejecutar comandos. Deja abierta esa terminal y visita `http://localhost:8000`. Comprueba que el servidor y el proxy aparecen disponibles en Coolify.

Usaremos `app.example.com` para la aplicación pública, `admin.example.com` para el panel y `hooks.example.com` para los eventos de GitHub. Configuraremos su [DNS y HTTPS](#módulo-p5-configura-el-dominio-y-https-en-las-dos-conexiones) después de crear el recurso de aplicación.

Hay dos recorridos diferentes:

~~~text
Código: rama → PR → comprobaciones → revisión → main → compilación en Coolify
Visita: consulta DNS y, después, navegador → Cloudflare → Traefik → Nginx → archivos estáticos
~~~

El DNS resuelve el nombre antes de la petición HTTP; no es otro proxy por el que pase esa petición. Los servicios de alojamiento administrados pueden resolver gran parte de esto. Una plataforma propia tiene sentido si quieres aprender y mantener estas piezas.

### Comprobación: comprueba el punto de partida y el resultado que buscamos

1. `npm run build` funciona y `docker version` informa de un servidor Docker activo.
2. El repositorio contiene el código y el lockfile, sin credenciales.
3. Cloudflare muestra la zona activa y puedes abrir Coolify por la conexión privada.

<!-- /study-guide:section:publish-p1-overview -->

---

<!-- study-guide:section:publish-p2-proxies -->
## Módulo P2: Construye y prueba el contenedor en tu computadora

La aplicación compila. Ahora empaquetaremos tanto su compilación como el servidor que entrega el resultado.

Crea `Dockerfile` en la raíz del proyecto:

~~~dockerfile
FROM node:24-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:stable-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist/my-portfolio/browser /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD wget -qO- http://127.0.0.1/en/ || exit 1
~~~

La primera etapa compila con Node; la final sirve los archivos con Nginx. Si tu proyecto tiene otro nombre de salida, sustituye `dist/my-portfolio/browser` por la carpeta real de la compilación. Las etiquetas de estas imágenes reciben actualizaciones: una etiqueta no garantiza resultados idénticos byte a byte en futuras compilaciones.

Crea `nginx.conf`:

~~~nginx
server {
  listen 80;
  server_name _;
  root /usr/share/nginx/html;
  index index.html;
  location = / { return 302 /en/; }
  location / { try_files $uri $uri/index.html =404; }
}
~~~

Este sitio está prerenderizado: cada ruta válida tiene su index.html. Una ruta desconocida recibe un 404 real. Una SPA renderizada en el navegador necesitaría otro fallback; no copies ese comportamiento a este ejemplo.

Crea `.dockerignore` para dejar dependencias locales, compilados y secretos fuera del contexto:

~~~text
node_modules
dist
.git
.angular
assets-originals
.env
.env.*
*.key
*.pem
~~~

~~~bash
docker build -t my-portfolio .
docker run --name portfolio-example --rm -p 127.0.0.1:8080:80 my-portfolio
~~~

Deja abierta la terminal y visita `http://localhost:8080/en/` desde otra ventana. Cuando termines, detén el contenedor con Ctrl+C.

Nginx entrega los archivos de esta aplicación. Después, Traefik recibirá peticiones para varios dominios y elegirá sus contenedores: eso es un proxy inverso. Cloudflare será otro proxy inverso, fuera del servidor. Nginx no actúa como proxy inverso en esta configuración; lo haría si le configuraras un destino, por ejemplo una API.

Un proxy de salida representa a un cliente al hacer peticiones. En nuestro recorrido público usamos proxies inversos que representan al servidor.

### Comprobación: construye y prueba el contenedor en tu computadora

1. Abre `/en/` y `/es/projects/first-project/` por el puerto 8080 y recarga ambas.
2. `curl -I http://localhost:8080/not-a-page` devuelve 404.
3. La aplicación carga con el servidor de desarrollo detenido.

<!-- /study-guide:section:publish-p2-proxies -->

---

<!-- study-guide:section:publish-p3-quality -->
## Módulo P3: Exige comprobaciones antes de permitir una publicación

El contenedor funciona. Antes de conectar el despliegue automático, impide que un cambio sin comprobar llegue a la rama de publicación.

La guía de Angular creó `npm run test:content`. Para otra aplicación, sustituye ese comando por sus pruebas reales; no añadas scripts de lint o pruebas que no existan para hacer coincidir el ejemplo. Crea `.github/workflows/checks.yml`:

~~~yaml
name: Checks
on:
  pull_request:
    branches: [main]
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: actions/setup-node@949feb2413d6458794dcd2491c4babbbce0c15c1 # v7.1.0
        with:
          node-version: 24
          cache: npm
      - run: npm ci
      - run: npm run test:content
      - run: npm run build
~~~

Un workflow es un archivo de automatización. Su job `test` corre en una máquina limpia y sus pasos van en orden. Aquí instala las dependencias del lockfile, prueba la validación del contenido y compila el sitio.

Sube una rama de trabajo y abre un PR a main. Deja que el workflow corra una vez. Después, en Settings → Rules → Rulesets de GitHub, crea un ruleset activo para main: exige PR, conversaciones de revisión resueltas y el check `test`; bloquea el borrado y el force push. Exige una aprobación humana si tienes otra persona que pueda revisar y comprueba la lista de bypass. Una insignia de estado no impide fusionar por sí sola.

Haz una modificación temporal e inocua que falle en una prueba del PR, comprueba que la fusión queda bloqueada y corrígela. Revisa el diff antes de fusionar. Así tendrás el control preparado antes del despliegue automático.

Prettier, ESLint y un escáner de seguridad añaden otras comprobaciones cuando se configuran. `AGENTS.md` puede guardar reglas para un asistente de IA; es una guía, no una garantía ejecutable. Las skills y las revisiones con IA ayudan, mientras una persona sigue siendo responsable de lo que se fusiona.

### Comprobación: exige comprobaciones antes de permitir una publicación

1. El PR muestra el check `test`.
2. Una prueba fallida impide fusionar a una cuenta sin bypass.
3. Restaura la prueba y comprueba que pasa; el ruleset está activo para main.

<!-- /study-guide:section:publish-p3-quality -->

---

<!-- study-guide:section:publish-p4-coolify -->
## Módulo P4: Conecta el repositorio y crea el recurso de aplicación

Los cambios ya se comprueban antes de main. Conecta Coolify al repositorio sin darle acceso a todos tus proyectos.

En Coolify abre Sources → Add → GitHub App. Sigue el registro en GitHub, instala la aplicación en tu cuenta u organización y selecciona solo el repositorio que vas a publicar. De vuelta en Coolify, comprueba que aparece entre los repositorios de esa fuente.

Crea un proyecto y una aplicación nueva desde esa GitHub App. Elige el servidor y el destino Docker:

| Campo | Valor del ejemplo |
| --- | --- |
| Repositorio | El de tu portfolio |
| Rama | main |
| Build pack | Dockerfile |
| Dockerfile location | /Dockerfile |
| Base directory | / |
| Ports Exposes | 80 |
| Dominio | https://app.example.com |

No añadas un mapeo público de puerto del host: Traefik llega al puerto 80 por la red privada de Docker. Deja apagado el despliegue automático por ahora. Puedes lanzar una primera compilación manual para verificar la clonación y el build; el dominio estará listo para uso público al terminar los siguientes pasos.

Coolify instala y configura Traefik para dirigir el dominio al recurso. Traefik reenvía la petición internamente a Nginx, que entrega los archivos. Un 502 suele indicar un problema en ese tramo: revisa el puerto expuesto y los logs del contenedor.

La GitHub App puede clonar aunque su webhook todavía no funcione. Un webhook es la notificación HTTP de un evento que disparará futuros despliegues. Le daremos una ruta pública limitada después de proteger el panel.

### Comprobación: conecta el repositorio y crea el recurso de aplicación

1. Coolify muestra el repositorio correcto.
2. Un despliegue manual puede clonarlo y compilarlo; revisa el log, además del color.
3. El recurso expone el puerto interno 80 sin un mapeo público. El despliegue automático sigue apagado.

<!-- /study-guide:section:publish-p4-coolify -->

---

<!-- study-guide:section:publish-p5-dns -->
## Módulo P5: Configura el dominio y HTTPS en las dos conexiones

El recurso existe. Conectaremos su nombre y prepararemos el certificado que verá Cloudflare en el origen.

Un registro DNS relaciona un nombre con un valor. Un A contiene una IPv4; AAAA, una IPv6; CNAME apunta a otro nombre; TXT guarda texto de verificación. Aquí usamos A porque el VPS tiene una IPv4 fija.

Primero, en SSL/TLS → Origin Server de Cloudflare, crea un certificado Origin CA para `app.example.com`, `admin.example.com` y `hooks.example.com`, o tus nombres equivalentes. Guarda el certificado PEM como `example-origin.pem` y su clave privada como `example-origin.key` fuera del repositorio. Anota el vencimiento.

En el servidor, mediante SSH, crea el directorio:

~~~bash
sudo install -d -m 700 /data/coolify/proxy/certs
~~~

Copia los dos archivos con scp usando tu cuenta SSH. En una instalación por defecto administrada como root, desde la carpeta local que los contiene:

~~~bash
scp example-origin.pem root@<SERVER_IP>:/data/coolify/proxy/certs/example-origin.pem
scp example-origin.key root@<SERVER_IP>:/data/coolify/proxy/certs/example-origin.key
~~~

En el servidor, restringe la clave con `sudo chmod 600 /data/coolify/proxy/certs/example-origin.key`. Nunca la pongas en Git. En Coolify, Servers → tu servidor → Proxy → Dynamic Configurations, añade `portfolio-certificate.yaml`:

~~~yaml
tls:
  certificates:
    - certFile: /traefik/certs/example-origin.pem
      keyFile: /traefik/certs/example-origin.key
~~~

Coolify monta ese directorio como /traefik/certs dentro del proxy. Guarda y revisa sus logs por si falla la carga. La [documentación de certificados propios](https://coolify.io/docs/core/networking/proxy/traefik/custom-ssl-certs) explica el montaje y la renovación.

Selecciona **Full (strict)** como modo de cifrado de la zona. El navegador verifica el certificado público de Cloudflare; Cloudflare verifica por separado el Origin CA de Traefik. Los navegadores normalmente no confían en un Origin CA al conectarse directamente al servidor.

En DNS → Records añade un registro A de nombre app con la IPv4 del servidor y **Proxied** activado, la nube naranja. Crea los mismos registros con proxy para admin y hooks al configurar esos hosts. El DNS responde con direcciones del borde de Cloudflare; eso no borra posibles exposiciones históricas de la IP del origen ni sustituye un firewall.

En este recurso nuevo todavía no se exige AOP. Si tu origen existente ya lo exige, configúralo en la zona antes de crear los registros; de otro modo fallará la primera petición. No traslades el orden de una zona nueva a un origen protegido que ya está funcionando.

Activa Always Use HTTPS de Cloudflare para redirigir las visitas a HTTPS. El ejercicio usa Origin CA y no depende de abrir HTTP para un desafío de Let's Encrypt. Otra estrategia de certificados puede exigir reglas de firewall diferentes.

### Comprobación: configura el dominio y HTTPS en las dos conexiones

1. `nslookup app.example.com` devuelve direcciones de Cloudflare.
2. `curl -I https://app.example.com/en/` obtiene una respuesta correcta sin desactivar la verificación del certificado.
3. Está seleccionado Full (strict); los nombres y el vencimiento del certificado coinciden con el recurso.

<!-- /study-guide:section:publish-p5-dns -->

---

<!-- study-guide:section:publish-p6-cloudflare -->
## Módulo P6: Autentica a Cloudflare en el origen y limita el firewall

El dominio público funciona. Full (strict) autentica tu servidor ante Cloudflare. Ahora autenticaremos a Cloudflare ante el servidor con Authenticated Origin Pulls (AOP), una comprobación de certificado de cliente.

Usa un certificado propio para esta zona. El AOP global comparte un certificado entre cuentas y no identifica tu zona. Trabaja en tu computadora, en Bash (Git Bash, Linux o macOS), con **OpenSSL 3.x**. Comprueba `openssl version`: debe indicar OpenSSL 3.x, no LibreSSL. En macOS, instálalo con `brew install openssl@3`, ejecuta `export PATH="$(brew --prefix openssl@3)/bin:$PATH"` en esa terminal y comprueba otra vez la versión. La [documentación de OpenSSL req](https://docs.openssl.org/3.3/man1/openssl-req/) explica `-noenc` y `-addext`.

Cada comando de solicitud fija `MSYS_NO_PATHCONV=1` solo para esa ejecución: Git Bash convertiría el subject `/CN=...` en una ruta de Windows. En Linux y macOS esa variable no cambia el comportamiento de OpenSSL.

~~~bash
mkdir aop-example
cd aop-example
chmod 700 .
MSYS_NO_PATHCONV=1 openssl req -x509 -newkey rsa:4096 -sha256 -days 1825 -keyout aop-ca.key -out aop-ca.crt -subj "/CN=example.com Origin Pull CA" -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign"
MSYS_NO_PATHCONV=1 openssl req -new -newkey rsa:2048 -noenc -keyout aop-client.key -out aop-client.csr -subj "/CN=example.com Origin Pull Client"
~~~

Elige una contraseña segura para la clave de la CA cuando se solicite. Crea `aop-client.ext` en esa carpeta:

~~~text
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=clientAuth
~~~

~~~bash
openssl x509 -req -in aop-client.csr -CA aop-ca.crt -CAkey aop-ca.key -CAcreateserial -out aop-client.crt -days 365 -sha256 -extfile aop-client.ext
chmod 600 aop-ca.key aop-client.key
openssl x509 -in aop-client.crt -noout -dates -issuer -subject
~~~

En la pestaña Authenticated Origin Pulls de Cloudflare, sección **Zone-level**, sube `aop-client.crt` con `aop-client.key` y actívalo. Sube el certificado de cliente, no el de la CA. Conserva fuera del servidor la clave privada de la CA; al servidor solo llega su certificado público:

~~~bash
scp aop-ca.crt root@<SERVER_IP>:/data/coolify/proxy/certs/aop-ca.crt
~~~

Añade `portfolio-aop.yaml` a la configuración dinámica de Coolify:

~~~yaml
tls:
  options:
    default:
      minVersion: VersionTLS12
      clientAuth:
        caFiles:
          - /traefik/certs/aop-ca.crt
        clientAuthType: RequireAndVerifyClientCert
~~~

La opción `default` se aplica a los routers HTTPS que no seleccionan otra opción TLS. En este servidor dedicado de una sola zona, comprueba que los routers de aplicación, panel y webhook no la sobrescriben. Guarda, revisa los logs del proxy y verifica la aplicación antes de seguir. El certificado por zona debe estar activado en Cloudflare antes de que el origen lo exija.

En un servidor compartido, prueba primero una opción con nombre en un router de ensayo y prepara cada zona antes de convertirla en default. Esa migración queda fuera de este ejercicio de una sola zona.

Prueba dos recorridos: la petición normal por Cloudflare debe seguir funcionando; una petición desde el servidor al proxy local sin certificado de cliente debe fallar. Descarga la raíz Origin CA correspondiente desde la [página oficial de Origin CA](https://developers.cloudflare.com/ssl/origin-configuration/origin-ca/) como `origin-ca-root.pem` en el servidor y ejecuta:

~~~bash
curl --resolve app.example.com:443:127.0.0.1 --cacert origin-ca-root.pem https://app.example.com/en/
~~~

El fallo esperado es la exigencia del certificado de cliente, no un certificado de servidor sin confianza. Un fallo genérico de conexión no demuestra AOP; revisa los logs del proxy. El [procedimiento oficial de AOP](https://developers.cloudflare.com/ssl/origin-configuration/authenticated-origin-pull/set-up/zone-level/) explica la activación y las alertas de vencimiento.

Finalmente, usa el firewall del proveedor del VPS para aceptar TCP 443 solo desde **todos los rangos IPv4 e IPv6 vigentes** de [Cloudflare IPs](https://www.cloudflare.com/ips/). Mantén SSH limitado a tu origen de administración, con una sesión y la consola del proveedor disponibles durante la prueba. Bloquea desde internet los mapeos directos de aplicaciones y los puertos de los paneles. En esta estrategia de certificados, el puerto público 80 puede quedar cerrado; las redirecciones HTTPS se resuelven en el borde.

El firewall limita los orígenes de red y AOP limita los certificados de cliente. Registra el vencimiento y la renovación tanto de Origin CA como del cliente AOP. Prepara los archivos renovados y comprueba el recorrido válido antes de retirar los anteriores.

### Comprobación: autentica a Cloudflare en el origen y limita el firewall

1. La página pública sigue funcionando por Cloudflare.
2. Desde el servidor, una petición sin certificado de cliente llega a Traefik y falla por ese motivo.
3. Desde otra máquina, el firewall bloquea el acceso directo a la IP del origen con el hostname correcto.
4. SSH sigue disponible y los vencimientos están registrados.

<!-- /study-guide:section:publish-p6-cloudflare -->

---

<!-- study-guide:section:publish-p7-protections -->
## Módulo P7: Protege el panel y expón solo el webhook de GitHub

La aplicación pública está protegida. El panel necesita comprobar la identidad de quien entra; GitHub necesita una sola ruta de eventos que no le pida iniciar sesión en Access.

Antes de crear un registro DNS público para el panel, en Cloudflare Zero Trust → Access → Applications añade una aplicación self-hosted para el hostname completo `admin.example.com`. Crea una política Allow para tu identidad o grupo mediante el proveedor de identidad que hayas configurado. Evita una regla Everyone y guarda la aplicación y la política.

Conserva el túnel SSH. Ahora configura el dominio de instancia de Coolify como `https://admin.example.com`, comprueba que Origin CA cubre ese nombre y crea su registro A con proxy apuntando al servidor. En incógnito, verifica que Access impide entrar antes de mostrar el panel. Autentícate y comprueba el panel y sus funciones en tiempo real; una pantalla de login no demuestra que funcione el destino.



El webhook usará otro hostname: `hooks.example.com`. En Dynamic Configurations del proxy añade `portfolio-hooks.yaml`:

~~~yaml
http:
  routers:
    portfolio-github-hook:
      entryPoints:
        - https
      rule: "Host(`hooks.example.com`) && Path(`/webhooks/source/github/events`) && Method(`POST`)"
      priority: 100
      service: portfolio-coolify
      tls:
        options: default
  services:
    portfolio-coolify:
      loadBalancer:
        servers:
          - url: http://coolify:8080
~~~

La regla coincide solo con ese hostname, esa ruta exacta y el método POST. Exige la opción AOP. En la red Docker predeterminada de Coolify, el destino es `coolify:8080`; confirma que ambos contenedores comparten esa red privada con `docker inspect coolify` y `docker inspect coolify-proxy`. Si tu instalación difiere, usa su servicio y puerto privados reales.

Deja el hostname hooks fuera de la aplicación Access del panel; si una aplicación Access más amplia lo incluye, acota esa política o excluye solo este hostname. Ningún otro router debe publicar el panel mediante hooks.

En Cloudflare DNS → Records crea un registro A de nombre hooks con la IPv4 del servidor y Proxied activado. Comprueba que Origin CA cubre `hooks.example.com` y que `nslookup hooks.example.com` devuelve direcciones de Cloudflare.

En la GitHub App configura la URL del webhook como `https://hooks.example.com/webhooks/source/github/events`. Conserva la coincidencia del secreto del webhook entre la aplicación y Coolify. GitHub firma las entregas y Coolify debe validar esa firma. Los service tokens de Access sirven para otras automatizaciones, pero el webhook de GitHub no envía esos headers por su cuenta.

Usa el dominio de instancia como dirección privada del panel y comprueba que los callbacks de la GitHub App siguen volviendo a él. No abras todo el panel para reparar un callback.

Cloudflare también filtra abuso en el borde. El plan Free incluye un conjunto limitado de reglas WAF administradas; los planes pagos amplían sus capacidades. Estos filtros complementan la validación de la aplicación y el mantenimiento del servidor.

### Comprobación: protege el panel y expón solo el webhook de GitHub

1. En incógnito, admin exige Access; después de iniciar sesión, el panel funciona.
2. `https://hooks.example.com/` y una ruta de webhook incorrecta nunca muestran el panel.
3. Se rechaza un evento falsificado; Recent Deliveries de GitHub muestra una entrega firmada correcta.
4. Los puertos del panel siguen sin ser accesibles directamente desde internet.

<!-- /study-guide:section:publish-p7-protections -->

---

<!-- study-guide:section:publish-p8-diagram -->
## Módulo P8: Publica un cambio y prueba el proceso completo

Las piezas están listas. Activa el despliegue automático del recurso en Coolify. Crea una rama, cambia una frase visible, abre un PR y espera sus comprobaciones y su revisión. Fusiona después de pasar ese control.

GitHub envía un evento firmado al hostname hooks. Coolify clona main, construye la imagen y arranca la versión nueva. Comprueba el SHA del commit en el log del despliegue; después pide la página pública y busca la frase nueva exacta. El éxito del webhook solo demuestra la entrega del evento.

Usa el mismo recurso de este servidor dedicado al ejercicio. Anota el SHA del commit que funciona y su frase visible; después desactiva el despliegue automático en Coolify. Crea una rama local con `git switch -c build-failure-check`. En su Dockerfile inserta `RUN exit 1` justo después de `RUN npm run build`, antes de la etapa de Nginx. Confirma ese archivo en Git y sube la rama a GitHub; no la fusiones en main.

En el recurso existente de Coolify cambia temporalmente la rama de origen de main a build-failure-check, guarda y despliega manualmente. Comprueba que el log identifica el commit de prueba y falla en `RUN exit 1`. Pide la página pública y verifica que sigue sirviendo la frase anterior. Después restaura la rama de origen del recurso a main, guarda, despliega el commit conocido y reactiva el despliegue automático. Esto comprueba un fallo **durante la compilación**, no cualquier fallo en ejecución: una aplicación puede compilar y tener una ruta rota. Revisa los health checks y practica redesplegar el commit que habías anotado.

La plataforma completa queda así:

~~~text
Código: rama → PR → pruebas + revisión → main → webhook firmado → Coolify → imagen
Visita: navegador → Cloudflare → firewall del proveedor → Traefik → Nginx → HTML
                  Full (strict) verifica el origen; AOP verifica al cliente en el origen
Admin: navegador → comprobación de identidad en Access → panel protegido
~~~

| Riesgo | Control y su límite |
| --- | --- |
| Acceso directo al origen | Firewall del proveedor; comprobar las dos familias IP y todos los puertos públicos |
| Otra cuenta de Cloudflare llegando al router protegido | Certificado AOP propio y opción TLS default obligatoria |
| Cambios sin comprobar que llegan a main | Check obligatorio, revisión y ausencia de bypass sin revisar |
| Un build fallido que reemplaza el sitio que funcionaba | Observar la versión anterior; los fallos en ejecución requieren otras pruebas |
| Panel de administración expuesto | Access, puertos privados y ningún router público alternativo |

Conserva un procedimiento breve: cómo desplegar, leer logs, renovar cada certificado, entrar por la conexión privada y restaurar una versión conocida. Guarda las credenciales en los servicios que las necesitan, fuera de Git y de la documentación pública.

### Preguntas para repasar

**¿Por qué hay dos certificados?** Full (strict) verifica al servidor. AOP verifica al cliente que se conecta a ese servidor; sus claves, autoridades de confianza y vencimientos son diferentes.

**¿Un CI verde garantiza el despliegue?** Comprueba los casos que realmente ejecuta. El check obligatorio bloquea la fusión; las pruebas de las rutas y del contenido público verifican la entrega.

**¿Qué demuestra un 2xx del webhook?** Que el receptor aceptó el evento. El log del despliegue y la página pública demuestran las etapas siguientes.

**¿Qué sigue siendo tu responsabilidad?** La autenticación y validación de la aplicación, el segundo factor de las cuentas, los backups, las actualizaciones y la recuperación. Un CDN o proxy inverso no toma esas decisiones por ti.

### Comprobación: publica un cambio y prueba el proceso completo

1. GitHub registra el evento firmado correcto y Coolify muestra el commit esperado.
2. El HTML público contiene la frase editada; las rutas válidas funcionan y las desconocidas devuelven 404.
3. El fallo de compilación provocado en el recurso existente deja disponible la versión anterior; al terminar, su rama de origen vuelve a ser main.
4. El procedimiento registra las renovaciones y la recuperación que realmente comprobaste.

<!-- /study-guide:section:publish-p8-diagram -->

## Vocabulario del recorrido

| Término | Significado en este ejemplo |
| --- | --- |
| Origen | El servidor al que Cloudflare envía la petición |
| Zona | El dominio administrado por Cloudflare y su configuración |
| Proxy inverso | Intermediario que recibe peticiones en nombre del servidor |
| CDN | Red distribuida que puede entregar contenido cerca de quien visita |
| TLS | Protocolo que cifra una conexión y permite comprobar certificados |
| CA | Autoridad que firma certificados; su clave privada debe protegerse |
| mTLS | Autenticación mediante certificados de ambos extremos de una conexión |
| CI | Integración continua: comprobaciones automáticas de los cambios |
| CD | Entrega o despliegue continuo, según dónde se conserve la decisión humana |
| Webhook | Notificación HTTP de un evento; no demuestra por sí sola un despliegue |
| Ruleset | Reglas de GitHub que controlan cómo puede cambiar una rama |
| WAF | Filtro de peticiones HTTP según reglas; no reemplaza la seguridad de la aplicación |
