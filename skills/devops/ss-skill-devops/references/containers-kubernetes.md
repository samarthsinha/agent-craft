# Containers and Kubernetes

Checked December 2026: Kubernetes 1.38 is current, and 1.35 to 1.38 receive patches. Helm 4 is current.

## Contents
- Dockerfile
- Deployment
- Rollout without dropped requests
- Resources
- Traffic
- Security
- Helm or Kustomize
- Diagnosing a pod

## Dockerfile

A Spring Boot service:

```dockerfile
# syntax=docker/dockerfile:1
FROM eclipse-temurin:25-jdk AS build
WORKDIR /src
COPY mvnw pom.xml ./
COPY .mvn .mvn
RUN --mount=type=cache,target=/root/.m2 ./mvnw --batch-mode dependency:go-offline
COPY src src
RUN --mount=type=cache,target=/root/.m2 ./mvnw --batch-mode package -DskipTests \
    && cp target/*.jar app.jar \
    && java -Djarmode=tools -jar app.jar extract --layers --destination layers

FROM eclipse-temurin:25-jre
WORKDIR /app
RUN useradd --system --uid 10001 app
COPY --from=build /src/layers/dependencies/ ./
COPY --from=build /src/layers/spring-boot-loader/ ./
COPY --from=build /src/layers/snapshot-dependencies/ ./
COPY --from=build /src/layers/application/ ./
USER 10001
ENV JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=75"
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "app.jar"]
```

- Order layers from rarely to often changed, so a code change doesn't download dependencies again.
- Use the exec form of `ENTRYPOINT`. The shell form makes the shell process 1, and the application never receives `SIGTERM`.
- Pin base images by digest in production, updated by a bot. The tags above are for readability.
- A numeric `USER` lets Kubernetes check `runAsNonRoot`.
- `ARG` and `ENV` stay in the image history. For build-time credentials use `RUN --mount=type=secret`.
- Add a `.dockerignore` with `.git`, `.env*`, build output and dependencies.
- For Node.js, run `node server.js` directly rather than through `npm start`, which may not forward signals.

## Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: orders
  labels: { app.kubernetes.io/name: orders }
spec:
  replicas: 3
  strategy:
    rollingUpdate: { maxUnavailable: 0, maxSurge: 1 }
  selector:
    matchLabels: { app.kubernetes.io/name: orders }
  template:
    metadata:
      labels: { app.kubernetes.io/name: orders }
    spec:
      serviceAccountName: orders
      automountServiceAccountToken: false
      terminationGracePeriodSeconds: 45
      securityContext:
        runAsNonRoot: true
        seccompProfile: { type: RuntimeDefault }
      topologySpreadConstraints:
        - maxSkew: 1
          topologyKey: topology.kubernetes.io/zone
          whenUnsatisfiable: ScheduleAnyway
          labelSelector:
            matchLabels: { app.kubernetes.io/name: orders }
      containers:
        - name: orders
          image: ghcr.io/acme/orders@sha256:0000000000000000000000000000000000000000000000000000000000000000
          ports: [{ name: http, containerPort: 8080 }]
          resources:
            requests: { cpu: 250m, memory: 768Mi }
            limits: { memory: 768Mi }
          startupProbe:
            httpGet: { path: /actuator/health/liveness, port: http }
            periodSeconds: 3
            failureThreshold: 40
          readinessProbe:
            httpGet: { path: /actuator/health/readiness, port: http }
            periodSeconds: 5
          livenessProbe:
            httpGet: { path: /actuator/health/liveness, port: http }
            periodSeconds: 10
          lifecycle:
            preStop:
              sleep: { seconds: 10 }
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities: { drop: [ALL] }
          volumeMounts: [{ name: tmp, mountPath: /tmp }]
      volumes: [{ name: tmp, emptyDir: {} }]
---
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: orders
spec:
  maxUnavailable: 1
  selector:
    matchLabels: { app.kubernetes.io/name: orders }
```

It also needs a ServiceAccount and a Service named `orders`.

## Rollout without dropped requests

When a pod is deleted, Kubernetes sends `SIGTERM` and removes it from the load balancer **at the same time**. New requests can still arrive for a few seconds.

1. `preStop` waits, while the application still serves.
2. The application gets `SIGTERM`, stops accepting work and finishes requests in progress. Spring Boot does this by default from 3.4, within `spring.lifecycle.timeout-per-shutdown-phase` (30 s).
3. `terminationGracePeriodSeconds` must exceed the two together: 10 + 30 < 45.

Keep the application's keep-alive timeout longer than the load balancer's idle timeout, or the balancer reuses closed connections and returns 502. Queue consumers stop fetching, finish and acknowledge.

Prove it: send steady traffic during `kubectl rollout restart` and count the errors.

## Resources

- **Memory:** request equal to limit, so a busy node doesn't kill the pod. The JVM needs room outside the heap, hence 75%.
- **CPU:** always set a request. A limit causes throttling, and many teams leave it out for latency-sensitive services. Follow the cluster's policy.
- Take the numbers from measured use, not from another service's file.
- **Autoscaling:** CPU suits compute-bound services. Queue depth or concurrency suits the rest. Check that the database can take `max replicas × pool size` connections.

## Traffic

The community **ingress-nginx** controller was scheduled for retirement in March 2026, with no security fixes afterwards. Don't use it for new clusters. Where it runs, plan a move to **Gateway API** or a maintained Ingress controller. The Ingress API itself still exists. Annotations don't carry over automatically, so list the ones in use first.

## Security

- Apply Pod Security Admission at `restricted` per namespace; the Deployment above is written for it.
- Start each namespace with a default-deny NetworkPolicy, then allow what is needed, including DNS. It only works if the network plugin enforces it.
- One service account per workload, with cloud access through workload identity, not node roles or keys.
- A Kubernetes Secret is only base64-encoded. Encrypt it at rest, restrict who can read it, and sync it from a secret manager.
- Admission policy requires images from your registry, by digest and with a valid attestation.

## Helm or Kustomize

Use Kustomize for your own services with small differences between environments. Use Helm for packages others install, or where the team already does. Avoid a chart that turns every field into a value. Review `helm template` or `kubectl diff` output, not only the values.

## Diagnosing a pod

```bash
kubectl -n shop get pods -o wide
kubectl -n shop describe pod orders-abc
kubectl -n shop logs orders-abc --previous
kubectl -n shop get events --sort-by=.lastTimestamp
kubectl -n shop rollout history deployment/orders
```

| State | Usual cause |
|---|---|
| `Pending` | Requests too large, taints, unbound volume |
| `ImagePullBackOff` | Wrong name or digest, registry credentials, wrong architecture |
| `CrashLoopBackOff` | Bad configuration, or liveness failing before start-up finishes |
| `OOMKilled` | Heap larger than the limit allows, or a leak |
| Running, not ready | Readiness path or port, or a dependency included in readiness |
| Ready, no traffic | Service selector or port, NetworkPolicy, route |

For an image without a shell, use `kubectl debug` with a temporary container.
