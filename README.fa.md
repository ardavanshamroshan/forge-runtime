<div align="center">
  <img src="https://raw.githubusercontent.com/ardavanshamroshan/forge-runtime/main/.github/readme/banner.png" alt="Forge Runtime" width="100%">
</div>

<p align="center"><a href="README.md">English</a> · <a href="README.md#install">نصب</a> · <a href="README.md#usage">نمونهٔ استفاده</a></p>

<h1 dir="rtl" lang="fa">هستهٔ مشترک برنامه‌های FastAPI با Forge Runtime</h1>

<p dir="rtl" lang="fa">این هسته را نوشتم تا هر ماژول بتواند سرویس‌های خودش را ثبت کند و وابستگی‌هایش را از یک محل بگیرد. با Gate و Policy می‌توانید تعیین کنید چه کسی اجازهٔ انجام یک کار را دارد، مثلاً چه کسی می‌تواند سفارش را لغو کند. حذف نرم و مدیریت اتصال به پایگاه داده و Redis هم از امکانات اختیاری هسته‌اند.</p>

<h2 dir="rtl" lang="fa">چرا ثبت و راه‌اندازی را جدا کردم؟</h2>

<p dir="rtl" lang="fa">اگر یک ماژول زودتر از ماژولی که سرویس مورد نیازش را فراهم می‌کند در فهرست قرار بگیرد، چه می‌شود؟ در <a href="tests/test_provider_lifecycle.py">آزمون چرخهٔ عمر</a> عمداً مصرف‌کننده را اول گذاشتم. برای اجرای آزمون‌ها از ریشهٔ مخزن به پایتون ۳٫۱۲ یا جدیدتر و uv نیاز دارید.</p>

```bash
uv sync
uv run python -m unittest discover -s tests -v
```

<p dir="rtl" lang="fa">ابتدا همهٔ ارائه‌دهنده‌ها سرویس‌هایشان را در مرحلهٔ <code dir="ltr">register</code> ثبت می‌کنند. سپس مرحلهٔ <code dir="ltr">boot</code> شروع می‌شود. در نتیجه مصرف‌کننده هنگام راه‌اندازی به سرویس مورد نیازش دسترسی دارد.</p>

```text
register consumer → register dependency → boot consumer → boot dependency
```

<p dir="rtl" lang="fa">با <a href="https://github.com/ardavanshamroshan/forge-kit/blob/main/README.fa.md">Forge Kit</a> پروژه را بسازید و با <a href="https://github.com/ardavanshamroshan/forge-console/blob/main/README.fa.md">Forge Console</a> ماژول‌هایش را اضافه کنید.</p>
