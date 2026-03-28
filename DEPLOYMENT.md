# Deployment Guide

Production-ready deployment instructions for the Document Processing System.

## Pre-Deployment Checklist

- [ ] Environment variables configured
- [ ] SSL certificates obtained (for HTTPS/WSS)
- [ ] Database backups configured
- [ ] Monitoring and alerting set up
- [ ] Secrets stored in secure vault
- [ ] Rate limiting configured
- [ ] CORS origins updated
- [ ] API documentation reviewed

## Docker Compose Deployment

### Production Configuration

```bash
# Use environment-specific file
docker-compose -f docker-compose.yml \
  -f docker-compose.prod.yml \
  up -d

# Scale workers
docker-compose up -d --scale celery_worker=5
```

### Environment Setup

Create `.env` with production values:

```env
# Database
DATABASE_URL=postgresql://prod_user:strong_password@postgres-host:5432/doc_processor

# Redis
REDIS_URL=redis://:password@redis-host:6379/0
CELERY_BROKER_URL=redis://:password@redis-host:6379/1

# API
DEBUG=False
CORS_ORIGINS=https://yourdomain.com,https://www.yourdomain.com

# Security
JWT_SECRET_KEY=<generate_with_secrets.token_urlsafe(32)>
JWT_ALGORITHM=HS256
JWT_EXPIRATION=3600
```

## Kubernetes Deployment

### Create Namespace

```bash
kubectl create namespace doc-processor
```

### PostgreSQL Deployment

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: postgres-pvc
  namespace: doc-processor
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 50Gi

---
apiVersion: v1
kind: Secret
metadata:
  name: postgres-secret
  namespace: doc-processor
type: Opaque
stringData:
  POSTGRES_PASSWORD: your-secure-password

---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgres
  namespace: doc-processor
spec:
  serviceName: postgres
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
        - name: postgres
          image: postgres:15-alpine
          ports:
            - containerPort: 5432
          env:
            - name: POSTGRES_DB
              value: doc_processor
            - name: POSTGRES_USER
              value: doc_user
            - name: POSTGRES_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: postgres-secret
                  key: POSTGRES_PASSWORD
          volumeMounts:
            - name: postgres-storage
              mountPath: /var/lib/postgresql/data
      volumeClaims:
        - metadata:
            name: postgres-storage
          spec:
            accessModes: ["ReadWriteOnce"]
            resources:
              requests:
                storage: 50Gi
```

### Redis Deployment

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: redis-config
  namespace: doc-processor
data:
  redis.conf: |
    requirepass your-redis-password
    maxmemory 2gb
    maxmemory-policy allkeys-lru

---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: redis
  namespace: doc-processor
spec:
  serviceName: redis
  replicas: 1
  selector:
    matchLabels:
      app: redis
  template:
    metadata:
      labels:
        app: redis
    spec:
      containers:
        - name: redis
          image: redis:7-alpine
          ports:
            - containerPort: 6379
          command:
            - redis-server
            - /etc/redis/redis.conf
          volumeMounts:
            - name: redis-config
              mountPath: /etc/redis
            - name: redis-storage
              mountPath: /data
      volumes:
        - name: redis-config
          configMap:
            name: redis-config
      volumeClaimTemplates:
        - metadata:
            name: redis-storage
          spec:
            accessModes: ["ReadWriteOnce"]
            resources:
              requests:
                storage: 10Gi
```

### Backend Deployment

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: backend-config
  namespace: doc-processor
data:
  DATABASE_URL: "postgresql://doc_user:password@postgres:5432/doc_processor"
  REDIS_URL: "redis://:password@redis:6379/0"
  DEBUG: "false"

---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: backend
  namespace: doc-processor
spec:
  replicas: 3
  selector:
    matchLabels:
      app: backend
  template:
    metadata:
      labels:
        app: backend
    spec:
      containers:
        - name: backend
          image: your-registry/doc-processor-backend:1.0.0
          ports:
            - containerPort: 8000
          envFrom:
            - configMapRef:
                name: backend-config
          livenessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 30
            periodSeconds: 10
          readinessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 10
            periodSeconds: 5
          resources:
            requests:
              cpu: 100m
              memory: 256Mi
            limits:
              cpu: 500m
              memory: 512Mi

---
apiVersion: v1
kind: Service
metadata:
  name: backend
  namespace: doc-processor
spec:
  selector:
    app: backend
  ports:
    - protocol: TCP
      port: 8000
      targetPort: 8000
  type: ClusterIP
```

### Worker Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: celery-worker
  namespace: doc-processor
spec:
  replicas: 5
  selector:
    matchLabels:
      app: celery-worker
  template:
    metadata:
      labels:
        app: celery-worker
    spec:
      containers:
        - name: worker
          image: your-registry/doc-processor-backend:1.0.0
          command:
            - celery
            - -A
            - app.workers
            - worker
            - --loglevel=info
            - -c
            - "4"
          envFrom:
            - configMapRef:
                name: backend-config
          resources:
            requests:
              cpu: 200m
              memory: 512Mi
            limits:
              cpu: 1000m
              memory: 1Gi
```

### Frontend Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: frontend
  namespace: doc-processor
spec:
  replicas: 2
  selector:
    matchLabels:
      app: frontend
  template:
    metadata:
      labels:
        app: frontend
    spec:
      containers:
        - name: frontend
          image: your-registry/doc-processor-frontend:1.0.0
          ports:
            - containerPort: 3000
          env:
            - name: VITE_API_URL
              value: "https://api.yourdomain.com"
          resources:
            requests:
              cpu: 100m
              memory: 128Mi
            limits:
              cpu: 250m
              memory: 256Mi
```

### Ingress Configuration

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: doc-processor-ingress
  namespace: doc-processor
spec:
  ingressClassName: nginx
  tls:
    - hosts:
        - yourdomain.com
      secretName: tls-secret
  rules:
    - host: yourdomain.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: frontend
                port:
                  number: 3000
          - path: /api/
            pathType: Prefix
            backend:
              service:
                name: backend
                port:
                  number: 8000
```

## Health Checks & Monitoring

### Kubernetes Probes

Health check endpoint: `GET /health`

```json
{
  "status": "healthy",
  "timestamp": "2024-03-25T10:30:45Z"
}
```

### Monitoring Setup

Install Prometheus and Grafana:

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install prometheus prometheus-community/kube-prometheus-stack \
  -n doc-processor
```

### Metrics Collection

Add to FastAPI:

```python
from prometheus_client import Counter, Histogram

document_uploads = Counter('document_uploads_total', 'Total uploads')
processing_duration = Histogram('document_processing_seconds', 'Processing time')
```

##Backup & Recovery

### Database Backup

```bash
# Daily backup
docker-compose exec postgres pg_dump -U user doc_processor > backup_$(date +%Y%m%d).sql

# Restore
psql -U user doc_processor < backup_20240325.sql
```

### Redis Persistence

Configure in Docker:

```yaml
redis:
  command: redis-server --appendonly yes
  volumes:
    - redis_data:/data
```

## SSL/TLS Configuration

### For Docker Compose with Nginx Reverse Proxy

```nginx
server {
    listen 443 ssl http2;
    server_name yourdomain.com;

    ssl_certificate /etc/nginx/certs/cert.pem;
    ssl_certificate_key /etc/nginx/certs/key.pem;

    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    location / {
        proxy_pass http://frontend:3000;
    }

    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    location /ws/ {
        proxy_pass http://backend:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "Upgrade";
    }
}
```

## Scaling Strategy

### Monitoring Queue Length

```python
# In worker monitoring task
from app.celery_app import celery_app

def check_queue_health():
    stats = celery_app.control.inspect().stats()
    queue_size = len(celery_app.control.inspect().reserved())

    if queue_size > 1000:
        # Scale up workers
        scale_workers(target_replicas=10)
```

### Auto-scaling Policy

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: worker-autoscaler
  namespace: doc-processor
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: celery-worker
  minReplicas: 2
  maxReplicas: 20
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 75
```

## Disaster Recovery

### RTO/RPO Goals

- **RTO**: 1 hour
- **RPO**: 1 hour

### Failover Procedure

1. Database failover to replica
2. Redis connection switchover
3. DNS update for backend
4. Worker reconnection

## Cost Optimization

- Use spot instances for workers
- Archive old events to cold storage
- Implement database query caching
- Use CDN for frontend assets

## Post-Deployment

1. **Health Verification**:

   ```bash
   curl https://yourdomain.com/health
   ```

2. **Load Testing**:

   ```bash
   docker run -it grafana/k6 run -  < load-test.js
   ```

3. **Monitoring Setup**:
   - Configure Datadog/New Relic
   - Set up alerts
   - Create dashboards

4. **Documentation**:
   - Update runbooks
   - Document API changes
   - Record deployment steps

## Troubleshooting

### Pod Won't Start

```bash
kubectl logs -n doc-processor pod-name
kubectl describe pod -n doc-processor pod-name
```

### Database Connection Issues

```bash
kubectl exec -it postgres-0 -n doc-processor -- psql -U doc_user -d doc_processor
```

### Worker Not Processing

```bash
kubectl exec -it celery-worker-xxx -n doc-processor -- \
  celery -A app.workers inspect active
```
