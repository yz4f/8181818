# ☁️ Deploy to Render & GitHub

يبدو أن **Git** غير مثبت على جهازك. لا مشكلة! اتبع الخطوات التالية لرفع البوت.

## 1️⃣ GitHub Setup (رفع الملفات)
1.  **أنشئ مستودع جديد (New Repository)**:
    *   اذهب إلى [GitHub](https://github.com/new).
    *   سمّه `ticket-system`.
    *   اجعله **Private** (خاص).
    *   اضغط **Create repository**.

2.  **رفع الملفات (اختر الطريقة الأسهل)**:
    *   **الطريقة أ (عبر المتصفح)**:
        *   في صفحة المستودع الجديد، اضغط على **uploading an existing file**.
        *   اسحب جميع المفات الموجودة في مجلد `pro_ticket_system` وأفلتها في المتصفح.
        *   اضغط **Commit changes**.
    
    *   **الطريقة ب (بتثبيت Git - أفضل)**:
        *   حمل وثبت [Git من هنا](https://git-scm.com/downloads).
        *   بعد التثبيت، افتح هذا المجلد، واضغط `Right Click -> Open in Terminal` واكتب:
        ```bash
        git init
        git add .
        git commit -m "first commit"
        git branch -M main
        git remote add origin https://github.com/YOUR_USERNAME/ticket-system.git
        git push -u origin main
        ```

## 2️⃣ Render Setup (تشغيل البوت)
1.  اذهب إلى [Render Dashboard](https://dashboard.render.com/).
2.  اضغط **New +** واختر **Web Service**.
3.  اربط حسابك بـ GitHub واختر المستودع `ticket-system`.
4.  **الإعدادات**:
    *   **Name**: `ticket-bot`
    *   **Runtime**: `Python 3`
    *   **Build Command**: `pip install -r requirements.txt`
    *   **Start Command**: `python bot.py`
5.  **المتغيرات البيئية (Environment Variables)** - **هام جداً!**:
    *   اضغط على **Advanced** أو **Environment** وأضف التالي (انسخها من التوكن والسيرفرات عندك):
        *   `TOKEN`
        *   `MAIN_GUILD_ID`
        *   `ADMIN_GUILD_ID`
        *   `ADMIN_CATEGORY_ID`
6.  اضغط **Create Web Service**.

## ✅ مبروك!
البوت الآن يعمل 24/7. إذا توقف البوت في الخطة المجانية، يمكنك استخدام خدمات مثل UptimeRobot لعمل "Ping" على رابط موقع Render الخاص ببوتك كل 5 دقائق.
