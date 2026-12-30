# RasadBin Desktop

نرم‌افزار دسکتاپ ویندوزی برای پایش و تحلیل حساب‌های Aave V3 روی BNB Chain.

## نسخه
1.0.0

## ویژگی‌ها

- داشبورد با نمایش وضعیت RPC، The Graph، و آمار حساب‌ها
- اسکن حساب‌ها با نمایش پیشرفت و ثبت خطاها
- جدول فرصت‌های لیکوییدیشن با جستجو، مرتب‌سازی، فیلتر و خروجی CSV
- جزئیات حساب با نمایش کامل اطلاعات
- تحلیل سودآوری تخمینی با اتصال به تجزیه‌گر سودآوری
- تاریخچه اسکن‌ها با ذخیره در SQLite
- تنظیمات با ذخیره امن در Windows Credential Manager
- حالت تاریک/روشن
- رابط فارسی RTL

## امنیت

این نرم‌افزار READ-ONLY است. هیچ قابلیتی برای:
- دریافت Private Key یا Seed Phrase
- اتصال Wallet
- ایجاد/ارسال Transaction
- اجرای Liquidation واقعی
- Flash Loan
- Signer

وجود ندارد.

## نصب

1. Python 3.12 را نصب کنید
2. وابستگی‌ها را نصب کنید: `pip install -r requirements.txt`
3. برنامه را اجرا کنید: `python main.py`

## ساخت EXE

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name RasadBin main.py
```

خروجی در `dist/RasadBin.exe` خواهد بود.

## ساختار پروژه

```
RasadBin_Desktop/
├── main.py
├── requirements.txt
├── README.md
├── config/settings.py
├── core/
│   ├── models.py
│   ├── scanner_adapter.py
│   ├── rpc_client.py
│   ├── graph_client.py
│   ├── account_analyzer.py
│   └── profitability_adapter.py
├── gui/
│   ├── main_window.py
│   ├── dashboard.py
│   ├── scanner_page.py
│   ├── opportunities_page.py
│   ├── account_details.py
│   ├── profitability_page.py
│   ├── history_page.py
│   ├── settings_page.py
│   └── styles.py
├── database/
│   ├── db.py
│   └── repository.py
├── workers/
│   └── scan_worker.py
├── tests/
│   └── test_basic.py
├── resources/icons/
├── logs/
├── exports/
└── build/
```

## محدودیت‌های باقی‌مانده

- PySide6 در محیط تست موجود نیست
- اتصال به RPC و The Graph نیازمند تنظیمات کاربر است
- اسکنر فعلی mock است - باید به اسکنر واقعی متصل شود
- ساخت EXE در این محیط امکان‌پذیر نیست
