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

## اجرای پروژه
```bash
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

## وضعیت
ماژول‌های accounts، tenants، subscriptions، catalog و orders دارای migration نسخه‌گذاری‌شده هستند. بخش‌های رزرو، میز، صندوق، پرداخت مشتری، انبار، وفاداری، اعلان و گزارش هنوز در نقشه توسعه‌اند. پیش از استقرار عمومی باید secret، دامنه، HTTPS، PostgreSQL، بکاپ و تست‌های امنیتی تنظیم شوند.
