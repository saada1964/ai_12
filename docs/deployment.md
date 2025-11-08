# دليل النشر والاستخدام

## متطلبات النظام

### المتطلبات الأساسية
- Python 3.9+
- PostgreSQL 14+ مع pgvector extension
- Redis (اختياري، للـ rate limiting و caching)
- Docker (اختياري)

### متطلبات النظام
- ذاكرة: 2GB RAM (4GB+ مفضل)
- مساحة تخزين: 10GB+ للبيانات والسجلات
- معالج: 2 cores (4+ cores مفضل)

## طرق النشر

### 1. النشر المحلي (Development)

#### تثبيت Python Dependencies
```bash
# إنشاء بيئة افتراضية
python -m venv venv

# تفعيل البيئة
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\\Scripts\\activate

# تثبيت المتطلبات
pip install -r requirements.txt
```

#### إعداد متغيرات البيئة
```bash
# نسخ ملف الإعدادات
cp .env.example .env

# تحرير الإعدادات
nano .env
```

#### إعداد قاعدة البيانات
```sql
-- إنشاء قاعدة البيانات
CREATE DATABASE crud_system;

-- الاتصال بقاعدة البيانات الجديدة
\\c crud_system

-- إضافة pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;
```

#### تشغيل التطبيق
```bash
# تشغيل التطبيق
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# التطبيق سيكون متاح على:
# http://localhost:8000
# Swagger UI: http://localhost:8000/docs
# ReDoc: http://localhost:8000/redoc
```

### 2. النشر مع Docker

#### Dockerfile
```dockerfile
FROM python:3.11-slim

# تثبيت المتطلبات النظام
RUN apt-get update && apt-get install -y \\
    gcc \\
    g++ \\
    && rm -rf /var/lib/apt/lists/*

# إنشاء مجلد العمل
WORKDIR /app

# نسخ ملفات Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# نسخ كود التطبيق
COPY . .

# إنشاء مجلد السجلات
RUN mkdir -p logs

# EXPOSE port
EXPOSE 8000

# تشغيل التطبيق
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

#### docker-compose.yml
```yaml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:password@db:5432/crud_system
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis
    volumes:
      - ./logs:/app/logs
    restart: unless-stopped

  db:
    image: pgvector/pgvector:pg15
    environment:
      POSTGRES_DB: crud_system
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./init.sql:/docker-entrypoint-initdb.d/init.sql
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:
```

#### تشغيل Docker
```bash
# بناء وتشغيل الخدمات
docker-compose up -d

# عرض السجلات
docker-compose logs -f app

# إيقاف الخدمات
docker-compose down
```

### 3. النشر على AWS

#### باستخدام AWS ECS (Fargate)

##### 1. إنشاء Task Definition
```json
{
  "family": "fastapi-crud",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "256",
  "memory": "512",
  "containerDefinitions": [
    {
      "name": "fastapi-app",
      "image": "your-ecr-repo/fastapi-crud:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "DATABASE_URL",
          "value": "postgresql+asyncpg://username:password@rds-endpoint:5432/crud_system"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/fastapi-crud",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

##### 2. إنشاء RDS Instance
```bash
aws rds create-db-instance \\
    --db-instance-identifier crud-system-db \\
    --db-instance-class db.t3.micro \\
    --engine postgres \\
    --engine-version 15.3 \\
    --master-username admin \\
    --master-user-password yourpassword \\
    --allocated-storage 20 \\
    --vpc-security-group-ids sg-12345678 \\
    --db-subnet-group-name default
```

##### 3. نشر الخدمة
```bash
# إنشاء service
aws ecs create-service \\
    --cluster fastapi-cluster \\
    --service-name fastapi-crud-service \\
    --task-definition fastapi-crud:1 \\
    --desired-count 2 \\
    --launch-type FARGATE \\
    --network-configuration "awsvpcConfiguration={subnets=[subnet-12345,subnet-67890],securityGroups=[sg-12345678],assignPublicIp=ENABLED}"
```

### 4. النشر على Google Cloud Platform

#### باستخدام Cloud Run

```bash
# بناء الصورة
gcloud builds submit --tag gcr.io/PROJECT_ID/fastapi-crud .

# نشر على Cloud Run
gcloud run deploy fastapi-crud \\
    --image gcr.io/PROJECT_ID/fastapi-crud \\
    --platform managed \\
    --region us-central1 \\
    --allow-unauthenticated \\
    --set-env-vars DATABASE_URL=postgresql://user:pass@host:5432/db \\
    --memory 1Gi \\
    --cpu 1 \\
    --min-instances 0 \\
    --max-instances 10
```

### 5. النشر على DigitalOcean

#### باستخدام App Platform

```yaml
# .do/app.yaml
name: fastapi-crud
services:
- name: web
  source_dir: /
  github:
    repo: your-username/fastapi-crud
    branch: main
  run_command: uvicorn main:app --host 0.0.0.0 --port $PORT
  environment_slug: python
  instance_count: 1
  instance_size_slug: basic-xxs
  envs:
  - key: DATABASE_URL
    value: ${db.DATABASE_URL}
  - key: SECRET_KEY
    value: your-secret-key
  http_port: 8000
databases:
- name: db
  engine: PG
  version: "15"
  num_nodes: 1
  size: db-s-dev-database
  version: "15"
```

## إعداد البيئة الإنتاجية

### متغيرات البيئة للإنتاج
```bash
# .env.production
DATABASE_URL=postgresql+asyncpg://username:password@host:5432/crud_system
DATABASE_URL_SYNC=postgresql+psycopg2://username:password@host:5432/crud_system

# أمان
SECRET_KEY=your-super-secret-key-change-this-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# API
API_TITLE=نظام CRUD شامل
API_VERSION=1.0.0
API_DESCRIPTION=نظام CRUD شامل باستخدام FastAPI

# CORS (للإنتاج، حدد المصادر الفعلية)
ALLOWED_ORIGINS=["https://yourdomain.com","https://app.yourdomain.com"]

# Rate Limiting
RATE_LIMIT_PER_MINUTE=60
RATE_LIMIT_PER_HOUR=1000

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/app.log

# Pagination
DEFAULT_PAGE_SIZE=20
MAX_PAGE_SIZE=100

# Environment
ENVIRONMENT=production
DEBUG=false

# Redis
REDIS_URL=redis://localhost:6379/0
```

### إعداد SSL/TLS
```nginx
# nginx.conf
server {
    listen 80;
    server_name yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com;
    
    ssl_certificate /path/to/certificate.crt;
    ssl_certificate_key /path/to/private.key;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## مراقبة الأداء

### إعداد Health Checks
```bash
# فحص سريع
curl -f http://localhost:8000/health

# فحص شامل مع قاعدة البيانات
curl -f http://localhost:8000/health/db
```

### مراقبة السجلات
```bash
# عرض السجلات المباشرة
tail -f logs/app_*.log

# عرض أخطاء فقط
grep "ERROR" logs/app_*.log
```

### استخدام Prometheus (اختياري)
```python
# في main.py
from prometheus_client import Counter, Histogram, generate_latest

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type="text/plain")

# تتبع الطلبات
request_count = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint', 'status'])
request_duration = Histogram('http_request_duration_seconds', 'HTTP request duration')

@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    
    request_count.labels(
        method=request.method,
        endpoint=request.url.path,
        status=response.status_code
    ).inc()
    
    request_duration.observe(time.time() - start_time)
    return response
```

## النسخ الاحتياطي

### نسخ احتياطي لقاعدة البيانات
```bash
# نسخة احتياطية
pg_dump -h localhost -U postgres crud_system > backup_$(date +%Y%m%d_%H%M%S).sql

# استعادة
psql -h localhost -U postgres crud_system < backup_20231107_120000.sql
```

### أتمتة النسخ الاحتياطي
```bash
#!/bin/bash
# backup.sh

DB_NAME="crud_system"
BACKUP_DIR="/backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/backup_$DATE.sql"

# إنشاء المجلد
mkdir -p $BACKUP_DIR

# نسخ احتياطي
pg_dump -h localhost -U postgres $DB_NAME > $BACKUP_FILE

# ضغط الملف
gzip $BACKUP_FILE

# حذف النسخ القديمة (أكثر من 30 يوم)
find $BACKUP_DIR -name "backup_*.sql.gz" -mtime +30 -delete

echo "تم إنشاء النسخة الاحتياطية: $BACKUP_FILE.gz"
```

### Cron Job للنسخ الاحتياطي
```bash
# تحرير crontab
crontab -e

# إضافة المهمة (تشغيل يومياً في 2:00 ص)
0 2 * * * /path/to/backup.sh >> /var/log/backup.log 2>&1
```

## الأمان في الإنتاج

### 1. تحديثات الأمان
```bash
# تحديث حزم Python
pip install --upgrade pip
pip-audit  # فحص الثغرات
pip install --upgrade -r requirements.txt
```

### 2. إعداد Firewall
```bash
# UFW (Ubuntu)
ufw allow 22    # SSH
ufw allow 80    # HTTP
ufw allow 443   # HTTPS
ufw allow 8000  # FastAPI (إذا كان مباشر)
ufw enable
```

### 3. مراقبة الأمان
```bash
# فحص العمليات
ps aux | grep uvicorn

# فحص المنافذ المفتوحة
netstat -tlnp

# مراقبة المحاولات المشبوهة
tail -f /var/log/auth.log
```

## استكشاف الأخطاء

### مشاكل شائعة وحلولها

#### 1. خطأ الاتصال بقاعدة البيانات
```bash
# فحص حالة PostgreSQL
sudo systemctl status postgresql

# فحص الاتصال
psql -h localhost -U postgres -d crud_system
```

#### 2. مشاكل الذاكرة
```bash
# مراقبة استخدام الذاكرة
free -h
ps aux --sort=-%mem | head

# مراقبة استهلاك CPU
top
htop
```

#### 3. مشاكل الأداء
```bash
# فحص استعلامات قاعدة البيانات البطيئة
sudo -u postgres psql -d crud_system -c "SELECT * FROM pg_stat_statements ORDER BY total_time DESC LIMIT 10;"
```

### السجلات التشخيصية
```python
# في main.py
import logging

# إعداد مستوى السجلات المفصل في التطوير
if settings.debug:
    logging.getLogger("sqlalchemy.engine").setLevel(logging.INFO)
    logging.getLogger("sqlalchemy.pool").setLevel(logging.DEBUG)
```

## الأداء والتحسين

### 1. تحسين قاعدة البيانات
```sql
-- إضافة فهارس للأعمدة الشائعة
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_conversations_user_id ON conversations(user_id);
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);

-- تحديث إحصائيات الجداول
ANALYZE;

-- تنظيف الجداول
VACUUM;
```

### 2. تحسين التطبيق
```python
# إعداد Connection Pool في main.py
from sqlalchemy.pool import QueuePool

engine = create_async_engine(
    settings.database_url,
    poolclass=QueuePool,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=3600,
)
```

### 3. استخدام Redis للكاش
```python
# في utils/cache.py
import redis
import json
from functools import wraps

redis_client = redis.from_url("redis://localhost:6379/0")

def cache_result(expire_time=300):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = f"{func.__name__}:{hash(str(args) + str(kwargs))}"
            
            # Try to get from cache
            cached_result = redis_client.get(cache_key)
            if cached_result:
                return json.loads(cached_result)
            
            # Execute function
            result = await func(*args, **kwargs)
            
            # Cache result
            redis_client.setex(
                cache_key, 
                expire_time, 
                json.dumps(result, default=str)
            )
            
            return result
        return wrapper
    return decorator
```

## خاتمة

هذا الدليل يغطي الجوانب الأساسية لنشر واستخدام نظام CRUD. للحصول على المساعدة الإضافية:

- راجع ملف README.md للأمثلة
- تحقق من ملف .env.example للإعدادات
- راجع السجلات في مجلد logs/
- استخدم /health endpoint للمراقبة

**ملاحظة مهمة**: تأكد من تغيير جميع كلمات المرور والمفاتيح السرية في بيئة الإنتاج!
