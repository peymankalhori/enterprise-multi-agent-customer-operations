# Engineering Technology Choices

## Why LangGraph Instead of Celery?

The core execution flow of this project is a stateful AI-agent workflow. It requires shared state, coordinated agent execution, persistent checkpoints, human approval interruptions, and workflow resumption.

LangGraph is responsible for:
- Coordinating the Manager, Investigation, and Knowledge agents.
- Managing shared workflow state.
- Executing independent agent branches.
- Persisting workflow checkpoints.
- Interrupting workflows for human approval.
- Resuming workflows after an approval decision.

Celery is primarily a distributed task queue. It is useful for dispatching independent background jobs, retries, scheduling, and scaling worker processes.

Celery was not added because the current project does not require a separate distributed task queue for its agent workflow. Adding it as another layer around the same LangGraph execution would increase infrastructure and operational complexity without addressing a demonstrated requirement.

This is an architectural scope decision, not a claim that Celery is unnecessary in every AI system.

## Potential Future Use of Celery

Celery may complement LangGraph if the platform later requires:
- Large-scale document ingestion and embedding jobs.
- High-volume batch evaluation.
- Scheduled maintenance or reporting.
- Independent notification and integration jobs.
- Distributed background processing with dedicated worker pools.

In that architecture, Celery would handle independent background tasks, while LangGraph would continue to manage the stateful multi-agent workflow.

## Responsibility Separation

| Component | Responsibility |
|---|---|
| LangGraph | Agent workflow orchestration and state transitions |
| PostgreSQL | Persistent application data and workflow-related records |
| LangGraph Checkpointer | Workflow checkpoint persistence and resume |
| ChromaDB | Vector storage and retrieval for policy knowledge |
| FastAPI | HTTP API and application entry points |
| Cloudflare Workers AI | Hosted language model and embedding inference |
| Docker Compose | Multi-service deployment |

## Model and Provider Choice

The project uses Cloudflare Workers AI with the `@cf/zai-org/glm-4.7-flash` model for language-model inference and `@cf/baai/bge-m3` for embeddings.

This avoids requiring a local Ollama deployment. Availability, quotas, latency, and pricing are subject to the provider's current service terms.
# تصمیم‌های فنی و انتخاب فناوری

## ۱. FastAPI

FastAPI برای پیاده‌سازی API انتخاب شده است.

دلایل:
- پشتیبانی از برنامه‌نویسی ناهمگام
- اعتبارسنجی ورودی با Pydantic
- تولید خودکار مستندات OpenAPI
- عملکرد مناسب برای سرویس‌های مبتنی بر Python

## ۲. PostgreSQL

PostgreSQL پایگاه داده اصلی سیستم است.

اطلاعات مشتریان، سفارش‌ها، پرداخت‌ها، تیکت‌ها و سوابق گردش‌کار در آن ذخیره می‌شوند.

## ۳. SQLAlchemy و Alembic

SQLAlchemy برای ارتباط با پایگاه داده و مدیریت مدل‌های داده استفاده شده است.

Alembic برای مدیریت نسخه‌بندی و اعمال تغییرات ساختار پایگاه داده استفاده می‌شود.

## ۴. LangGraph

LangGraph برای ارکستریشن چندعاملی انتخاب شده است.

دلایل:
- مدیریت وضعیت مشترک
- تعریف گردش‌کارهای مرحله‌ای
- اجرای موازی وظایف
- کنترل مسیر پردازش
- پشتیبانی از توقف و ادامه اجرا
- پشتیبانی از Human-in-the-Loop

## ۵. ChromaDB

ChromaDB برای ذخیره embeddingها و بازیابی معنایی مستندات استفاده می‌شود.

## ۶. Cloudflare Workers AI

برای دسترسی به مدل زبانی و embedding از Cloudflare Workers AI استفاده شده است.

مدل زبانی:
@cf/zai-org/glm-4.7-flash

مدل embedding:
@cf/baai/bge-m3

این معماری نیاز به اجرای مدل زبانی به‌صورت محلی را کاهش می‌دهد.

## ۷. چرا Celery استفاده نشده است؟

در نسخه فعلی، LangGraph مسئول مدیریت گردش‌کار عامل‌ها است.

نیاز اصلی پروژه اجرای مرحله‌ای عامل‌ها، مدیریت وضعیت و توقف برای تأیید انسانی است.

افزودن Celery در این مرحله به معنای اضافه شدن زیرساخت صف، Worker و مدیریت وظایف جداگانه بود؛ بدون اینکه نیاز فعلی پروژه الزاماً به آن وابسته باشد.

Celery می‌تواند در توسعه‌های آینده برای پردازش‌های پس‌زمینه مستقل مانند زمان‌بندی، اعلان‌ها یا پردازش حجیم اسناد اضافه شود.

## ۸. چرا Docker؟

Docker برای ایجاد محیط اجرای قابل‌تکرار و جداسازی سرویس API و PostgreSQL استفاده شده است.

Docker Compose اجرای هماهنگ سرویس‌ها را ساده می‌کند.