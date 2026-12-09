# Diferencial contra la API en Python (herramientas propias de DEV-B)

No son la suite del TESTER ni cuentan para el veredicto. Comparan la API en Java con la API en Python de
la imagen `movil-buscador-api:latest`. Todo corre en contenedores propios, sin puertos publicados y sin
el compose ni los volúmenes del proyecto. Solo datos sintéticos.

## 1. Utilidades y fuente de placas (JUnit)

Los esperados salen de Python 3.12 + pydantic 2.14.4, en un contenedor sin red, y quedan en
`src/test/resources/diferencial-*.tsv`. Para regenerarlos, desde la raíz del worktree (Git Bash):

    MSYS_NO_PATHCONV=1 docker run --rm --network none -v "$(pwd -W)/services/api-java/diferencial:/d:ro" \
      --entrypoint python movil-buscador-api:latest /d/genera_utilidades.py \
      > services/api-java/src/test/resources/diferencial-python.tsv
    MSYS_NO_PATHCONV=1 docker run --rm --network none -w /app -v "$(pwd -W)/services/api-java/diferencial:/d:ro" \
      --entrypoint python movil-buscador-api:latest /d/genera_fuente.py \
      > services/api-java/src/test/resources/diferencial-fuente.tsv

Y la prueba, con Maven en un contenedor propio y su propio volumen de `.m2`:

    MSYS_NO_PATHCONV=1 docker run --rm -v devb-m2:/root/.m2 -v "$(pwd -W):/build" \
      -w /build/services/api-java maven:3.10.2-eclipse-temurin-21-noble mvn -B test

## 2. Enrutamiento (`rutas.sh`)

Manda los mismos pedidos raros (caminos, métodos, escapes) a la API en Python (`apipy`, uvicorn sin
migrar) y a la Java (`api`) en la red interna del entorno aislado, y compara estado, código, Allow,
Location y Content-Type. Necesita un `.env` propio fuera del repo (POSTGRES_USER, POSTGRES_PASSWORD,
POSTGRES_DB, AUTH_DB_CLAVE, AUTH_JWT_SECRETO, JWT_SECRETO, CAPTURA_LLAVE, API_APP_CLAVE,
CLAVE_USUARIOS_PRUEBA, DATABASE_URL y MIGRACION_DATABASE_URL), con valores aleatorios que no se imprimen.

    C="docker compose -p devb --env-file <.env propio> -f services/api-java/diferencial/compose-aislado.yml"
    $C --profile py up -d --build api apipy
    MSYS_NO_PATHCONV=1 $C run --rm --no-deps -T -v "$(pwd -W)/services/api-java/diferencial/rutas.sh:/rutas.sh:ro" \
      --entrypoint bash api /rutas.sh
    $C --profile py down

## 3. Rostro y revisión (M-5)

Con el perfil `py`, el entorno levanta `apipy` (la API en Python con el mismo entorno que `api`) y
`doble` (`doble/doble.py`, que hace de motor y de fuente de personas). El doble elige la respuesta por
`CASO=x;` en el motivo y guarda el sha256 de lo que recibe (`/recibidos`), para N3. Los esperados de
`isdigit`, `int()` y `repr` de la referencia y los de `Content-Encoding` de httpx se generan sin red,
igual que en la sección 1:

    MSYS_NO_PATHCONV=1 docker run --rm --network none -v "$(pwd -W)/services/api-java/diferencial:/d:ro" \
      --entrypoint python movil-buscador-api:latest /d/genera_referencia.py \
      > services/api-java/src/test/resources/diferencial-referencia.tsv
    MSYS_NO_PATHCONV=1 docker run --rm --network none -v "$(pwd -W)/services/api-java/diferencial:/d:ro" \
      --entrypoint python movil-buscador-api:latest /d/genera_cuerpos.py \
      > services/api-java/src/test/resources/diferencial-cuerpos.tsv

Los diferenciales en vivo corren con el Python de `apipy`, que trae httpx y asyncpg:

    $C --profile py up -d --build api apipy doble
    P="$C --profile py run --rm --no-deps -T -e CLAVE_USUARIOS_PRUEBA -e DATABASE_URL \
      -v $(pwd -W)/services/api-java/diferencial:/r:ro -w /r --entrypoint python apipy"
    MSYS_NO_PATHCONV=1 $P /r/rostro.py          # HU-05 y HU-06, N3 y N6: "RESUMEN: n iguales, 0 distintos"
    MSYS_NO_PATHCONV=1 $P /r/escritura.py      # rutas de escritura con ;x, %3B y variantes, con sesion (N4)
    MSYS_NO_PATHCONV=1 $P /r/profundidad.py     # anidamiento máximo de JSON en las dos API
    MSYS_NO_PATHCONV=1 $P /r/carrera.py java 40 # N9, con PURGA_S=1 en el entorno al levantar
    MSYS_NO_PATHCONV=1 $P /r/purga.py crear java   # 1.13; ver el docstring para el resto de la secuencia

Antes de cada corrida conviene desbloquear las cuentas de prueba (`control_acceso`), porque los casos
de login fallido las bloquean.
