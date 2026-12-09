# syntax=docker/dockerfile:1
# API Movil Buscador en Java 21 + Spring Boot 4.1.3 (ADR-0021, CONTRATO-API-JAVA C1 a C7).
# Dos etapas: build con Maven y Temurin 21 JDK; ejecucion con Temurin 21 JRE fijado por version,
# usuario sin privilegios (UID 10001), sin python, sin codigo fuente ni pruebas.
# El contrato publicado (contratos/api/openapi.json) llega por el contexto adicional "contratos"
# (docker-compose.java.yml) y se sirve tal cual en /openapi.json (1.2).

FROM maven:3.10.2-eclipse-temurin-21-noble AS build
WORKDIR /build/services/api-java
COPY --from=contratos openapi.json /build/contratos/api/openapi.json
COPY pom.xml ./
RUN --mount=type=cache,target=/root/.m2 mvn -B -q dependency:go-offline
COPY src ./src
RUN --mount=type=cache,target=/root/.m2 mvn -B -q -DskipTests package

FROM eclipse-temurin:21.0.13.1_2-jre-noble
RUN useradd --create-home --uid 10001 api
WORKDIR /app
COPY --from=build /build/services/api-java/target/api.jar /app/api.jar
# Flyway no manda datos de uso a Redgate.
ENV REDGATE_DISABLE_TELEMETRY=true
USER api
EXPOSE 8000

# Sin python (C2): curl, que ya trae la imagen JRE. start_period largo por el arranque de la JVM.
HEALTHCHECK --interval=10s --timeout=3s --start-period=60s --retries=3 \
    CMD ["curl", "-fsS", "-o", "/dev/null", "--max-time", "2", "http://127.0.0.1:8000/openapi.json"]

# Sin argumento: migra y despues sirve. Con argumento: migrar | cargar-usuarios (CONTRATO-API-JAVA §3.6).
# El temporal va a /tmp (tmpfs en el compose, C4).
ENTRYPOINT ["java", "-Djava.io.tmpdir=/tmp", "-jar", "/app/api.jar"]
