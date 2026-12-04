# PROYECTO_MSMGC

## Integrantes

David Blanco

Yael Ordaz

## Descripción del reto

### Contexto

La movilidad urbana, se define como la habilidad de transportarse de un lugar a otro1 y es fundamental para el desarrollo económico y social y la calidad de vida de los habitantes de una ciudad. Desde hace un tiempo, asociar la movilidad con el uso del automóvil ha sido un signo distintivo de progreso. Sin embargo, esta asociación ya no es posible hoy. El crecimiento y uso indiscriminado del automóvil —que fomenta políticas públicas erróneamente asociadas con la movilidad sostenible—genera efectos negativos enormes en los niveles económico, ambiental y social en México.

Durante las últimas décadas, ha existido una tendencia alarmante de un incremento en el uso de automóviles en México. Los Kilómetros-Auto Recorridos (VKT por sus siglas en Inglés) se han triplicado, de 106 millones en 1990, a 339 millones en 2010. Ésto se correlaciona simultáneamente con un incremento en los impactos negativos asociados a los autos, como el smog, accidentes, enfermedades y congestión vehicular2.

Para que México pueda estar entre las economías más grandes del mundo, es necesario mejorar la movilidad en sus ciudades, lo que es crítico para las actividades económicas y la calidad de vida de millones de personas.

Este reto te permitirá contribuir a la solución del problema de movilidad urbana en México, mediante un enfoque que reduzca la congestión vehicular al simular de manera gráfica el tráfico, representando la salida de un sistema multi agentes.

### Reto

El reto consiste en proponer una solución al problema de movilidad urbana en México, mediante un enfoque que reduzca la congestión vehicular al simular de manera gráfica el tráfico, representando la salida de un sistema multi agentes.

Imagina una solución que implemente una de las siguientes estrategias de ejemplo:

Controlar y asignar los espacios de estacionamiento disponible en una zona de la ciudad, evitando así que los autos estén dando vueltas para encontrar estacionamiento.

Compartir tu vehículo con otras personas. Aumentando la ocupación de los vehículos, reduciría el número de vehículos en las calles.

Tomar las rutas menos congestionadas. Quizás no más las cortas, pero las rutas con menos tráfico. Más movilidad, menos consumo, menos contaminación.

Que permita a los semáforos coordinar sus tiempos y, así, reducir la congestión de un cruce. O, quizás, indicar en qué momento un vehículo va a cruzar una intersección y que de esta forma, el semáforo puede determinar el momento y duración de la luz verde.


## Ejecución con Docker

Esta sección explica cómo instalar Docker y correr la simulación completa (servidor de agentes en Python y visualización en WebGL) con un solo comando.

### Requisitos

* Un equipo con Linux (Ubuntu o Debian) y acceso a `sudo`. En Windows o macOS se puede usar Docker Desktop (ver más abajo).
* Conexión a internet para descargar las imágenes la primera vez.
* Tener clonado el repositorio y estar dentro de la carpeta donde se encuentra el archivo `docker-compose.yml`.

### 1. Instalar Docker (Ubuntu / Debian)

Los siguientes comandos instalan Docker Engine y el plugin de Docker Compose desde el repositorio oficial de Docker. Si usas Debian, cambia `ubuntu` por `debian` en las dos líneas donde aparece la URL.

```bash
# Dependencias
sudo apt-get update
sudo apt-get install -y ca-certificates curl

# Llave del repositorio oficial de Docker
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

# Agregar el repositorio
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Instalar Docker y Docker Compose
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

Para comprobar que quedó instalado:

```bash
sudo docker --version
sudo docker compose version
sudo docker run hello-world
```

Si Docker no está activo, se inicia con:

```bash
sudo systemctl enable --now docker
```

Las instrucciones oficiales y actualizadas para cada sistema están en <https://docs.docker.com/engine/install/>.

#### Windows y macOS

Instala Docker Desktop desde <https://www.docker.com/products/docker-desktop/>, ábrelo y espera a que indique que está en ejecución. Los comandos de abajo son los mismos, sin `sudo`.

### 2. Correr la simulación

Desde la carpeta del proyecto /Project donde está el `docker-compose.yml`:

```bash
sudo docker compose up --build
```

La opción `--build` reconstruye las imágenes antes de iniciar, por lo que siempre se usa la versión más reciente del código. La primera vez tarda varios minutos porque descarga las dependencias.

Cuando la terminal muestre que el servidor y el front están listos, abre el navegador en:

* Visualización: <http://localhost:5173> (puerto por defecto de Vite; si el `docker-compose.yml` publica otro, usa ese).
* Servidor de agentes: <http://localhost:8585> (el front se conecta a este puerto).

Para dejarlo corriendo en segundo plano, agrega `-d`:

```bash
sudo docker compose up --build -d
```

### 3. Detener la simulación

Si la terminal está en primer plano, detén con `Ctrl + C`. Para apagar y eliminar los contenedores:

```bash
sudo docker compose down
```

### Reiniciar desde cero

Cuando se cambie el código o se quiera una ejecución limpia, se apaga y se vuelve a construir:

```bash
sudo docker compose down
sudo docker compose up --build
```

### Comandos útiles

```bash
# Ver los contenedores en ejecución
sudo docker compose ps

# Ver los mensajes del servidor y del front
sudo docker compose logs -f

# Ver los mensajes de un solo servicio (el nombre está en docker-compose.yml)
sudo docker compose logs -f <nombre-del-servicio>

# Reconstruir sin usar la caché (si algo no se actualiza)
sudo docker compose build --no-cache
```

### Problemas comunes

* **`permission denied` al usar Docker sin `sudo`:** ejecuta los comandos con `sudo`, como en esta guía.
* **`port is already allocated` o puerto en uso:** otro programa está ocupando el 8585 o el 5173. Ciérralo, o ejecuta `sudo docker compose down` por si quedó una ejecución anterior activa.
* **La página abre pero no aparecen agentes:** revisa que el servidor esté corriendo (`sudo docker compose ps`) y que el puerto 8585 esté publicado en el `docker-compose.yml`, ya que el navegador se conecta a `http://localhost:8585`.
* **Cambios en el código que no se reflejan:** vuelve a correr `sudo docker compose up --build`.

