# گردش‌کار LangGraph

## ۱. معرفی

LangGraph برای مدیریت جریان اجرای عامل‌ها، وضعیت مشترک، کنترل مسیر پردازش و توقف و ادامه گردش‌کار استفاده شده است.

## ۲. ساختار گراف

گردش‌کار فعلی شامل مراحل زیر است:

1. START
2. manager_plan
3. investigation و knowledge به‌صورت موازی
4. manager_review
5. manager_synthesize
6. approval_gate
7. END

## ۳. توضیح مراحل

### manager_plan
برنامه اولیه پردازش را تعیین می‌کند.

در نسخه فعلی، برنامه شامل دو وظیفه Investigation و Knowledge است.

### investigation
اطلاعات مشتری و سوابق عملیاتی را از پایگاه داده بررسی می‌کند.

### knowledge
مستندات مرتبط را از پایگاه دانش بازیابی می‌کند.

### manager_review
خروجی عامل‌های تخصصی را بررسی می‌کند.

در صورت شکست یکی از عامل‌ها یا نبود خروجی معتبر، پردازش به‌عنوان شکست ثبت می‌شود.

### manager_synthesize
نتایج را ترکیب کرده و پاسخ نهایی را تولید می‌کند.

### approval_gate
بررسی می‌کند آیا درخواست نیازمند تأیید انسانی است یا خیر.

در صورت نیاز، اجرای گردش‌کار متوقف شده و وضعیت آن ذخیره می‌شود.

## ۴. وضعیت مشترک AgentState

وضعیت گردش‌کار شامل اطلاعاتی مانند موارد زیر است:

- request_id
- workflow_run_id
- customer_id
- user_message
- plan
- investigation_result
- policy_result
- manager_result
- وضعیت اجرای عامل‌ها
- خطاهای احتمالی
- needs_human_approval
- approval_status
- final_response
- status

## ۵. توقف و ادامه اجرا

برای پشتیبانی از Human-in-the-Loop از قابلیت interrupt در LangGraph استفاده شده است.

وضعیت گردش‌کار و اطلاعات checkpoint در PostgreSQL نگهداری می‌شوند.

پس از تصمیم اپراتور، گردش‌کار می‌تواند با استفاده از وضعیت ذخیره‌شده ادامه پیدا کند.

## ۶. وضعیت‌های گردش‌کار

- planning
- investigating
- reviewing
- synthesizing
- waiting_for_approval
- completed
- failed

## ۷. نکته معماری

این نسخه دارای برنامه‌ریزی اولیه ثابت است و نباید به‌عنوان سیستم دارای Planner پویا یا Replanning هوشمند معرفی شود.