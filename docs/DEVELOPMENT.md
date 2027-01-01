# راهنمای اجرای محلی

## پیش‌نیاز
- Python 3.10 یا جدیدتر
- pip و محیط مجازی

## راه‌اندازی
```bash
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
# Linux/macOS:
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

فایل `.env.example` را به `.env` کپی کنید و متغیرها را در Shell بارگذاری کنید. dotenv فعلاً به وابستگی‌ها اضافه نشده است.

## ساخت دیتابیس اولیه
```bash
python manage.py makemigrations accounts tenants
python manage.py migrate
python manage.py createsuperuser
python manage.py check
python manage.py test
python manage.py runserver
```

پنل ادمین: `/admin/`  
سلامت سرویس: `/health/`  
ورود: `/accounts/login/`

## PostgreSQL
برای تست و تولید، `DATABASE_URL` را با آدرس PostgreSQL تنظیم کنید. تست‌های رقابت و قفل‌گذاری باید روی PostgreSQL اجرا شوند؛ SQLite جایگزین تست هم‌زمانی تولید نیست.

## هشدار وضعیت
این شاخه اسکلت اجرایی اولیه و مدل‌های پایه هویت و Tenant را دارد. ماژول‌های سفارش، منو، رزرو، صندوق، انبار، گزارش، پیامک و migrations تولیدشده هنوز پیاده‌سازی نشده‌اند. پیش از استقرار عمومی باید secret، دامنه، HTTPS، PostgreSQL، migrations، بکاپ و تست‌های امنیتی تنظیم شوند.
