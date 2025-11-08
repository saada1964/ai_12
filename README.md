# نظام CRUD شامل باستخدام FastAPI

نظام CRUD متقدم ومتكامل يستخدم FastAPI و PostgreSQL مع دعم pgvector للبحث الدلالي.

## المميزات

- ✅ **14 نموذج معقد** مع علاقات متقدمة
- ✅ **نظام CRUD شامل** لكل نموذج
- ✅ **API موثقة** مع Swagger/OpenAPI
- ✅ **Authentication & Authorization**
- ✅ **Rate Limiting**
- ✅ **Error Handling متقدم**
- ✅ **Logging شامل**
- ✅ **Tests شاملة**
- ✅ **Pagination & Filtering**
- ✅ **PgVector للبحث الدلالي**
- ✅ **Type Safety** مع Pydantic
- ✅ **Async/Await** support

## النماذج المدعومة

### نماذج المستخدمين
- **User** - إدارة المستخدمين
- **ActiveSession** - جلسات المستخدمين النشطة

### نماذج الذكاء الاصطناعي
- **LLMModel** - نماذج الذكاء الاصطناعي
- **Tool** - الأدوات
- **Conversation** - المحادثات
- **Message** - الرسائل

### نماذج الملفات
- **File** - الملفات
- **FileChunk** - أجزاء الملفات (مع embeddings)

### نماذج السجلات
- **UsageLog** - سجل الاستخدام
- **CreditCode** - أكواد الشحن
- **CreditTransaction** - معاملات الشحن

### نماذج الدفع
- **PaymentMethod** - طرق الدفع
- **PaymentRecord** - سجل الدفعات
- **Subscription** - الاشتراكات

## هيكل المشروع

```
fastapi_crud/
├── api/                    # API Routes
│   ├── routers/            # Routers منفصلة
│   └── middleware/         # Middleware
├── crud/                   # نظام CRUD
│   ├── schemas/           # Pydantic Schemas
│   └── operations/        # عمليات CRUD
├── core/                  # Core Configuration
│   ├── config.py          # إعدادات التطبيق
│   └── logger.py          # نظام السجلات
├── database/              # Database Configuration
│   └── database.py        # إعداد قاعدة البيانات
├── models/                # SQLAlchemy Models
│   └── models.py          # نماذج البيانات
├── tests/                 # اختبارات
├── docs/                  # التوثيق
├── requirements.txt       # التبعيات
├── .env.example          # مثال الإعدادات
└── README.md             # دليل المشروع
```

## التثبيت والإعداد

### 1. تثبيت المتطلبات

```bash
pip install -r requirements.txt
```

### 2. إعداد متغيرات البيئة

```bash
cp .env.example .env
# قم بتعديل ملف .env بالقيم المناسبة
```

### 3. إعداد قاعدة البيانات

تأكد من تشغيل PostgreSQL مع pgvector extension:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

### 4. تشغيل التطبيق

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## الاستخدام

### API Documentation
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Example Requests

#### إنشاء مستخدم
```bash
POST /api/v1/users
Content-Type: application/json

{
    "username": "john_doe",
    "email": "john@example.com",
    "hashed_password": "hashed_password"
}
```

#### الحصول على قائمة المستخدمين
```bash
GET /api/v1/users?page=1&size=20&search=john
```

#### تحديث مستخدم
```bash
PUT /api/v1/users/{user_id}
Content-Type: application/json

{
    "balance": 150000
}
```

## التطوير

### هيكل Schema

```python
# إنشاء
class UserCreate(BaseModel):
    username: str
    email: EmailStr
    hashed_password: str
    balance: int = 100000

# القراءة
class UserRead(BaseModel):
    id: int
    username: str
    email: str
    balance: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

# التحديث
class UserUpdate(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    balance: Optional[int] = None
    is_active: Optional[bool] = None
```

### هيكل CRUD

```python
class UserCRUD:
    def create(self, db: AsyncSession, obj_data: UserCreate) -> User:
        pass
    
    def get(self, db: AsyncSession, id: int) -> Optional[User]:
        pass
    
    def get_multi(
        self, 
        db: AsyncSession, 
        skip: int = 0, 
        limit: int = 100,
        filters: Optional[dict] = None
    ) -> List[User]:
        pass
    
    def update(self, db: AsyncSession, id: int, obj_data: UserUpdate) -> User:
        pass
    
    def delete(self, db: AsyncSession, id: int) -> bool:
        pass
```

## اختبارات

```bash
# تشغيل جميع الاختبارات
pytest

# تشغيل اختبار محدد
pytest tests/test_user_crud.py

# تشغيل مع coverage
pytest --cov=crud.operations tests/
```

## المساهمة

1. Fork المشروع
2. إنشاء branch للميزة الجديدة (`git checkout -b feature/AmazingFeature`)
3. Commit التغييرات (`git commit -m 'Add some AmazingFeature'`)
4. Push للـ branch (`git push origin feature/AmazingFeature`)
5. فتح Pull Request

## الترخيص

هذا المشروع مرخص تحت رخصة MIT - راجع ملف [LICENSE](LICENSE) للتفاصيل.

## الدعم

للحصول على الدعم، يرجى فتح issue في GitHub أو التواصل مع المطور.
