# SRE Ticket Booking

SRE course project. This is a ticket booking system built with FastAPI microservices.

Covered areas: 6+ services, Docker, Docker Swarm, Kubernetes, Terraform, Ansible, Prometheus, Grafana, SLI/SLO, incident simulation, and postmortem.

## What is inside

Backend services:

- `api-gateway` - single entry point for the frontend
- `auth-service` - login/register demo
- `user-service` - user profiles
- `event-service` - events list and ticket availability
- `booking-service` - ticket booking, main service for the incident scenario
- `payment-service` - payment demo
- `notification-service` - notification demo

Supporting components:

- `frontend` - Nginx UI
- `postgres` - stores bookings
- `redis` - additional supporting component
- `prometheus` - metrics collection
- `grafana` - dashboard

## Quick start

```bash
docker compose up -d --build
```

Open:

- App: http://localhost:8080
- API Gateway: http://localhost:8081
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3001

Grafana login:

```text
admin / admin
```

Check containers:

```bash
docker compose ps
```

## Main flow

In the frontend, you can:

1. View events.
2. Select an event.
3. Create a booking.
4. Check service status.
5. View recent bookings.

API examples:

```bash
curl http://localhost:8081/api/events
```

```bash
curl -X POST http://localhost:8081/api/bookings ^
  -H "Content-Type: application/json" ^
  -d "{\"user_id\":\"u-1001\",\"event_id\":\"evt-101\",\"quantity\":1}"
```

## Incident simulation

Incident: `booking-service` gets a wrong PostgreSQL host and cannot create bookings.

Start the incident:

```bash
docker compose -f docker-compose.yml -f docker-compose.incident.yml up -d booking-service
```

Expected result:

- booking request returns `503`
- `booking-service /ready` fails
- Prometheus records errors
- Grafana shows error rate increase

Recover the service:

```bash
docker compose up -d booking-service
```

## Docker Swarm

```bash
docker compose build
docker swarm init
docker stack deploy -c docker-stack.yml ticket
docker stack services ticket
```

## Kubernetes

Manifests are in `k8s/`.

```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secret.yaml
kubectl apply -f k8s/postgres.yaml
kubectl apply -f k8s/apps.yaml
kubectl apply -f k8s/frontend.yaml
```

NodePorts:

- frontend: `30080`
- api-gateway: `30081`

Kubernetes incident patch:

```bash
kubectl patch deployment booking-service -n ticket-booking --patch-file k8s/incident-patch.yaml
```

## Terraform and Ansible

Terraform:

- directory: `terraform/`
- purpose: VM, network, and security group provisioning

Ansible:

- directory: `ansible/`
- purpose: Docker installation, stack deployment, and health checks

## Monitoring

Prometheus config:

```text
monitoring/prometheus/prometheus.yml
```

Alert rules:

```text
monitoring/prometheus/alert_rules.yml
```

Grafana dashboard:

```text
monitoring/grafana/provisioning/dashboards/ticket-booking-dashboard.json
```

All FastAPI services expose metrics on `/metrics`.


