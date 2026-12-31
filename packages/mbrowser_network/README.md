# mbrowser_network

ماژول پایش شبکه برای MBrowser.

## یکپارچه‌سازی

- بلوپرینت `network_bp` را ثبت کنید.
- برنامه اصلی باید `Flask-Login` را پیکربندی کند و `flask_wtf.csrf.CSRFProtect(app)` را فعال کند.
- هسته باید `core.storage.get_user_storage_path` و `core.storage.sanitize_unicode_filename` را ارائه دهد.
- مسیرهای داشبورد و API فقط برای کاربر احراز هویت‌شده در دسترس هستند.

## API

- `POST /api/ping`: تست اتصال با CSRF.
- `POST /api/export_report`: تولید JSON حاوی زمان، کاربر، سیستم میزبان، رابط‌ها، ترافیک و تست سوکت و ذخیره در مسیر استاندارد کاربر.

خطاهای API پیام عمومی فارسی و کد HTTP مناسب برمی‌گردانند؛ جزئیات استثنا فقط در لاگ `mbrowser.network` ثبت می‌شود.
