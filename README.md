# Construction CRM · 21-dars davomi

Bu yangi SaaS yoki login demo emas: **20-darsdagi construction-crm** shu nom,
API URLlari va DB tarixi bilan `backend/app/modules` tuzilmasiga ko‘chirildi.
`frontend/` endi Next.js App Router bilan to‘ldirilgan: ommaviy xonadon katalogi
va xodimlar CRM’i. Python 3.11, FastAPI, async SQLModel/SQLAlchemy + psycopg,
PostgreSQL 18 ishlatiladi. Alembic va interaktiv CLI alohida sync connection ishlatadi.

## Tuzilma

```text
construction-crm/
├── .github/workflows/deploy.yml
├── backend/
│   ├── alembic/{env.py,versions/}
│   ├── app/
│   │   ├── core/{config.py,db.py,security.py,clock.py,observability.py}
│   │   ├── modules/
│   │   │   ├── auth/{router.py,schemas.py,models.py,service.py}
│   │   │   ├── users/{router.py,schemas.py,models.py,service.py}
│   │   │   ├── catalog/{router.py,schemas.py,models.py,service.py}
│   │   │   ├── leads/{router.py,schemas.py,models.py,service.py}
│   │   │   ├── public/{router.py,service.py}
│   │   │   └── inventory/{router.py,schemas.py,service.py}
│   │   ├── main.py
│   │   ├── seed.py
│   │   ├── seed_demo.py          # opt-in, empty DB only, separate demo stack
│   │   ├── bootstrap.py
│   │   └── restrict_runtime.py
│   ├── tests/test_crm.py
│   ├── alembic/versions/
│   ├── alembic.ini
│   ├── Dockerfile
│   ├── Dockerfile.dev
│   ├── pyproject.toml
│   └── uv.lock
├── frontend/                      # Next.js App Router (buyer landing + CRM)
│   ├── src/app/                   # /, /kirish, /crm/*
│   ├── src/features/{landing,crm,auth,shell}/
│   ├── src/components/ui/
│   ├── src/lib/{api,types,stage,format,landing-model,server}.ts
│   ├── src/styles/
│   ├── public/fonts/              # self-hosted Manrope + Instrument Serif
│   ├── Dockerfile, Dockerfile.dev
│   └── package.json, pnpm-lock.yaml
├── deploy/                        # rollar, Nginx, backup va release
├── scripts/                       # env generatori, izolatsiyalangan test, demo stack
├── docs/ux-review.md
├── PRODUCT.md
├── DESIGN.md
├── .env.example
├── docker-compose.yml
├── docker-compose.dev.yml
├── docker-compose.demo.yml
├── AGENTS.md
└── Makefile
```

Model bir marta e’lon qilinadi: `Company/Complex/Apartment` — catalog,
`Lead` — leads, `User/Audit` — users, `RefreshSession` — auth ichida.
public va inventory shu modellarni qayta ishlatadi. `service.py` query va biznes
qoidalarini birga saqlaydi; `router.py` HTTP parametrlarini oladi va service’ni chaqiradi.

## 1. O‘rnatish

21-darsdagi to‘rtta yo‘ldan bittasini tanlang: Windowsda Docker Desktop yoki
WSL2 ichida Docker Engine; Mac’da Desktop yoki Colima. Avval quyidagilar o‘tsin:

```bash
docker version
docker compose version
docker run --rm hello-world
```

WSL yo‘lida barcha keyingi buyruqlar Ubuntu terminalida bajariladi. Repo
`~/projects/construction-crm`da tursin. Make ixtiyoriy; Windows PowerShell’da
quyidagi to‘liq Compose buyruqlaridan foydalaning. Bash skriptlari Mac, WSL,
Linux yoki Git Bash uchun.

## 2. Yangi bo‘sh o‘quv bazasini ishga tushirish

ZIPni alohida papkaga oching va **construction-crm ildiziga** kiring.
Env fayl hali yo‘q bo‘lsa bir marta yarating:

```powershell
# Windows PowerShell
py -3.11 scripts/init_env.py
```

```bash
# Mac Terminal yoki WSL Ubuntu; Python 3.11 ishlatsa bo‘ladi
python3 scripts/init_env.py
```

Generator parollarni tasodifiy yaratadi, ekranga chiqarmaydi va mavjud `.env`ni
almashtirmaydi. `.env.example`ni nusxalashning o‘zi yetmaydi: unda placeholder bor.
Keyin barcha platformalarda:

```bash
docker compose --env-file .env -f docker-compose.yml config --quiet
docker compose --env-file .env -f docker-compose.yml build
docker compose --env-file .env -f docker-compose.yml up -d --wait
docker compose --env-file .env -f docker-compose.yml ps -a
```

`db` va `backend` healthy, `migrate` Exited (0) bo‘lsin.
http://localhost:8012/ready va http://localhost:8012/docs ochilsin.
DB host portiga chiqarilmagan. API hostning faqat loopback portida ochilgan.

**Faqat yangi bo‘sh o‘quv bazasida** demo katalogni yarating:

```bash
docker compose --env-file .env -f docker-compose.yml exec backend python -m app.seed
docker compose --env-file .env -f docker-compose.yml exec backend python -m app.bootstrap
```

Bootstrap `Company slug`, username va 12–128 belgilik parol so‘raydi. Masalan,
demo katalog bilan ishlash uchun `demo-a` slugini tanlang. Parolni o‘zingiz
tanlang; terminalga ko‘rinmay teriladi. Seed mavjud kompaniya bor bazada rad etiladi.
Production’da demo seed ishlatmang; birinchi haqiqiy company/admin uchun faqat
interaktiv bootstrap’dan foydalaning.

## 2.1 Frontend va izolatsiyalangan demo stack

Ommaviy katalog va CRM bir Next.js ilovasida: `/` — xaridor sahifasi, `/kirish` va
`/crm/*` — xodimlar ish maydoni. Brauzer API’ga bir origin’dagi `/api/v1/*` rewrite
orqali murojaat qiladi; tokenlar `sessionStorage`da, refresh rotation saqlanadi.

Demo stack **alohida Compose project va alohida volume** ishlatadi. U asosiy
`construction-crm` bazasiga tegmaydi va faqat bo‘sh bazada seed qiladi:

```bash
DEMO_ADMIN_PASSWORD='kamida-12-belgi' bash scripts/demo.sh
```

Windows’da Git Bash yoki WSL kerak. Skript `crm-demo` projectini, `18013` API va
`13000` frontend portini ishlatadi. Natija:

- `http://localhost:13000/` — 4 blok × 7 qavat × 2 xonadon = 56 xonadonli demo katalog;
- `http://localhost:13000/kirish` — `demo-admin`, `demo-seller`, `demo-viewer`;
- parol — `DEMO_ADMIN_PASSWORD`.

To‘xtatish va demo volume’ini o‘chirish (faqat shu project):

```bash
docker compose -p crm-demo --env-file .env -f docker-compose.yml -f docker-compose.demo.yml down -v
```

Frontend’ni lokal node bilan ishlatish:

```bash
cd frontend
cmd /c "pnpm install"      # PowerShell’da pnpm.ps1 bloklangan bo‘lsa
cmd /c "pnpm dev"          # http://localhost:3000, API_INTERNAL_URL backend’ga
cmd /c "pnpm typecheck"
cmd /c "pnpm test"
cmd /c "pnpm build"
```

`next.config.mjs` `/api/v1/:path*`ni `API_INTERNAL_URL` (default
`http://127.0.0.1:8012`)ga proksi qiladi. Demo Compose’da bu `http://backend:8000`
va `ALLOWED_HOSTS`ga `backend` qo‘shiladi. `PUBLIC_COMPANY_SLUG` qaysi kompaniya
katalogi ochilishini belgilaydi (default `demo-a`); `demo-*` slug’lar UI’da
«Demo» belgisi bilan ko‘rinadi.

Ko‘rinish va o‘lchangan natijalar: `docs/screenshots` (before/after, 1440 va 390)
va `docs/ux-review.md`. 3D yuklanish/FPS faqat sahifadagi “Texnik ko‘rsatkich”
disclosure’ida ko‘rsatiladi; o‘lchanmagan raqam yozilmaydi.

## 3. Saqlangan API kontrakti

Swagger Authorize uchun `/api/v1/auth/login`ga **form username/password** yuboriladi.
Ommaviy `/register` yo‘q: birinchi admin bootstrap bilan, xodimlar admin orqali
yaratiladi. Mavjud xususiyatlar saqlangan:

- `/api/v1/auth/login`, `/refresh`, `/me`, `/logout-all`: access JWT, refresh rotation,
  ishlatilgan refresh qayta yuborilsa sessiya bekor bo‘lishi, credential version.
  `/me` endi `company_slug` va `company_name`ni ham qaytaradi (demo belgisi uchun).
- `/api/v1/companies/{slug}/profil`, `/majmualar`, `/kvartiralar`, `/arizalar`:
  ochiq katalog/ariza. `arizalar` ixtiyoriy `request_key` qabul qiladi va takroriy
  yuborishda o‘sha arizani qaytaradi (idempotent).
- `/api/v1/crm/arizalar`: company bo‘yicha filtr, boyitilgan xonadon konteksti,
  bosqich va version tekshiruvi.
- `/api/v1/crm/arizalar/{id}/izohlar`: ichki eslatma/qo‘ng‘iroq/uchrashuv tarixi.
- `/api/v1/crm/dashboard?days=7|30|90`: bitta davr va bitta manbadan kunlik dinamika,
  bosqichlar, konversiya va xonadon holati.
- `/api/v1/crm/users`, `/{user_id}/deactivate`, `/audit`: faqat company admini.
- `/api/v1/crm/catalog/*`, `/api/v1/crm/inventory/*`: mavjud CRUD va narx amallari.

Xonadon `availability`ni qo‘lda o‘zgartirish endpointi **yo‘q**; sotuv faqat bron
tasdiqlash oqimi orqali bo‘lishi kerak. Shu sababli `won` bosqichi Kanban’da ham,
karta sahifasida ham faol tugma emas — qoida matn bilan ko‘rsatiladi.

Admin/seller/viewer huquqlari, audit va 404 orqali begona company obyektini
yashirish saqlangan. Navbat, Redis, Celery va MinIO hozirgi minimal tarkibga kirmaydi.

## 4. Mavjud 20-dars bazasini davom ettirish

Kod papkasi o‘zgarishi DBni avtomatik ko‘chirmaydi. Yangi named volume eski
hostdagi DB yoki `crm-lesson21-local_db_data` volume’idan mustaqil.

1. Eski CRMni commit qiling. Eski Compose va env faylini saqlang. Yangi ZIPni
   uning ustiga to‘liq yozmang; kod diffini ko‘rib yangi papkaga o‘ting.
2. Eski bazaning backupini **eski ulanish bilan** oling. `pg_dump -Fc` ishlating.
   Containerdagi PostgreSQL 18 uchun o‘sha image’dagi pg_dump eng qulay.
   Alohida bazaga restore qilib kompaniya, user va yozuvlar sonini tekshiring.
3. To‘rtta eski revision o‘zgarmagan: `19_catalog → 19_source → 20_identity →
   20_refresh`; ustiga faqat qo‘shimcha `21_lead_activity` qo‘shildi (lead
   `request_key`, `lead_notes`). Yangi papkada migrations o‘rniga
   `backend/alembic` bor. `alembic stamp` yoki jadvallarni qayta yaratish kerak emas.
4. Ayni Engine’da mavjud volume’dan foydalanilsa, to‘g‘ri nomni `docker volume ls`
   bilan topib alohida override yozing; quyidagi `name`ni o‘zingiznikiga almashtiring:

   ```yaml
   volumes:
     db_data:
       external: true
       name: crm-lesson21-local_db_data
   ```

   Eski DB va yangi DB containerini bitta volume bilan birga yurgizmang.
   PostgreSQL major versiyasi, PGDATA yo‘li va `crm_owner/crm_app` rollari mos
   bo‘lsin. Faqat shular tekshirilgandan so‘ng eski DBni to‘xtatib yangi stackni
   override bilan yoqing. Mos bo‘lmasa **dump/restore** orqali yangi volumega o‘ting.
5. Mavjud DBda env generatoridan kelgan yangi parollar ishlamaydi. `.env`da
   ayni DB rollarining haqiqiy parollarini lokal editor orqali sozlang;
   **JWT_SECRET’ni saqlash** eski tokenlarning imzosini saqlaydi. Env o‘zgarishi
   mavjud PostgreSQL rol parolini avtomatik almashtirmaydi.
6. Mavjud bazada **seed ishlatmang**. Upgrade, `/ready`, eski login, company A/B
   chegarasi va oldingi ariza/user IDlarini tekshiring. Redisli keyingi bosqich
   checkpointini bu 20-dars asosidagi paket bilan orqaga almashtirmang.

## 5. Development va test

```bash
docker compose --env-file .env -f docker-compose.yml -f docker-compose.dev.yml up -d --build --wait
```

Ikkinchi fayl birinchisiga qo‘shiladi. `Dockerfile.dev` dev dependency’larni ham
o‘rnatadi, app kodi bind mount bo‘ladi, Uvicorn `--reload` bilan qayta yuklanadi.
`.venv` mount qilinmaydi: Windows/Mac virtual muhiti Linux image’iga ko‘chmaydi.
`backend/alembic` migratsiyalarini o‘zgartirgach `migrate`ni qayta ishga tushiring.
Production’da `--reload` va source bind mount yo‘q.

```bash
# Faqat alohida disposable test stackini yaratadi; testlar app DBda bajarilmaydi.
bash scripts/test.sh
```

Skript alohida Compose project/volume va 18012 port ishlatadi. Bash yo‘q Windows’da
o‘sha buyruqlarni PowerShell’da qo‘lda bajaring: `docker compose -p <noyob-nom>
--env-file .env -f docker-compose.yml -f docker-compose.dev.yml up -d --build --wait`,
`exec -T -e ENVIRONMENT=test backend pytest -q`, oxirida `down -v`. Tugaganda faqat
o‘sha test volume’ini `down -v` bilan o‘chiradi. Port band bo‘lsa test portini
almashtiring. Testlar tenant chegarasi, login/refresh reuse, RBAC,
deactivate/logout, DBda saqlanish, runtime rolning DDLni bajara olmasligi,
`request_key` idempotentligi, boyitilgan ariza konteksti, izohlar izolatsiyasi va
dashboard davrini tekshiradi.

Make o‘rnatilgan bo‘lsa `make config`, `make build`, `make up`, `make dev`,
`make logs`, `make down`, `make test`, `make backup` bor. Make majburiy emas.
Oddiy `down` named volume’ni saqlaydi. `down -v`ni ishlayotgan bazada ishlatmang.

## 6. Production’ga chiqarish

Paket production uchun asoslarni beradi: multi-stage image, UID 10001,
read-only app filesystem, dropped capabilities, log rotation, DB va migration
rollari, readiness, immutable image tag, testdan keyingi CI/CD, backup va
Nginx HTTPS/rate limit namunasi. **ZIPni ochishning o‘zi real deploy emas.**

1. 22-dars bo‘yicha Ubuntu VPS, domen, Docker Engine/Compose, Nginx va sertifikat
   tayyorlang. Build image’i hozir **linux/amd64**; ARM serverga workflow’ni moslang.
2. Alohida deploy user uchun `/srv/construction-crm` yarating va shu loyihaga
   egalik bering. Docker guruhiga faqat ishonchli deploy userni qo‘shing.
3. Loyiha fayllarini joylang, serverda `python3 scripts/init_env.py` bajaring.
   `.env`da `ENVIRONMENT=production`, `ALLOWED_HOSTS`ga API va frontend domenini
   qo‘shing; localhost va 127.0.0.1 healthcheck uchun qolsin. Frontend API’ga
   same-origin rewrite orqali murojaat qilgani uchun `CORS_ORIGINS=[]` yetarli;
   faqat brauzer boshqa origin’dan chaqirsa, aniq HTTPS originini kiriting.
4. `/srv/construction-crm/.env` faqat serverda tursin, `chmod 600 .env` qiling.
   Birinchi ishga tushirishdan oldin `config --quiet` bajaring. `config`ni
   `--quiet`siz chat/logga chiqarmang: parollar ochilib qolishi mumkin.
5. `deploy/nginx.conf`dagi domen va sertifikat yo‘llarini o‘zingiznikiga almashtiring.
   Serverda Nginx HTTP konteksti uchun ulang; `sudo nginx -t`, so‘ng reload.
   API faqat 127.0.0.1:8012’da, tashqi trafik Nginx orqali o‘tadi. Shu qatlamdagi
   login/refresh va public ariza limitlari production’da kerak.
6. GitHub repoda Actions’ni yoqing. GHCR package’ni public qiling yoki serverni
   private package uchun read-only token bilan bir marta `docker login ghcr.io`
   orqali sozlang. Registry tokenini `.env` yoki workflow matniga yozmang.
7. GitHub → Settings → Environments → `production` yarating. Repository Variables:
   `DEPLOY_ENABLED=true`, `DEPLOY_HOST`, `DEPLOY_USER`,
   `HEALTH_URL=https://api.sizning-domeningiz.uz/ready`. Secrets:
   `DEPLOY_SSH_KEY` va **ishonchli manbadan solishtirilgan** server fingerprinti
   bilan `DEPLOY_KNOWN_HOSTS`. Serverga faqat public SSH key qo‘shiladi.
8. PR’da test va container sinovi; `main` push’da test → build → GHCR image →
   SSH deploy. VPS source’dan qayta build qilmaydi. `DEPLOY_ENABLED` yo‘q bo‘lsa
   deploy job ishlamaydi. Bu workflow **construction-crm reponing ildizi** uchun;
   kurs platformasining workflow/deploy sozlamasini almashtirmang.
9. Release migrationdan oldin backup oladi, so‘ng API healthcheckni kutadi.
   Xato bo‘lsa oldingi API image’ini qaytarishga urinadi; **DB downgrade qilmaydi**.
   Destructive migrationga avtomatik rollback yetmaydi: expand/contract va
   oldingi image bilan moslikni review qiling. Bu bitta backend containerli
   boshlang‘ich deploy; yangilanish paytida qisqa uzilish bo‘lishi mumkin.
10. HTTPS `/ready`, Swagger, login, begona company uchun 404 va rate limitni
    tekshiring. Sertifikat avtomatik yangilanishini, server yangilanishlarini va
    disk/RAM kuzatuvini sozlang. Birinchi production company/adminni bootstrap qiling.

Deploydan keyingi lokal boshqaruvda image tagini saqlash uchun:

```bash
docker compose --env-file .env --env-file deployment.env -f docker-compose.yml ps
```

`deployment.env`ni faqat muvaffaqiyatli release yozadi. Keyingi `up`da ham shu
ikki env faylni bering; aks holda lokal image nomi tanlanishi mumkin.

## 7. Backup va tiklash mashqi

```bash
bash deploy/backup.sh
```

`backups/*.dump` lokal serverdagi nusxa. Uni boshqa server yoki private omborga
ham ko‘chirish va saqlash muddatini belgilash operator vazifasi. Volume backup emas.
Dump user/customer ma’lumotlarini saqlashi mumkin; uni Git yoki chatga yubormang.

Restore mashqini **faqat alohida disposable DB**ga qiling. Masalan, container
ichidagi `crm_restore_check` nomi hali mavjud emasligini tekshirib:

```bash
docker compose exec -T db createdb -U postgres -O crm_owner crm_restore_check
docker compose exec -T db pg_restore -U postgres -d crm_restore_check --exit-on-error < backups/TANLANGAN.dump
docker compose exec -T db psql -U postgres -d crm_restore_check -c 'SELECT count(*) FROM companies; SELECT version_num FROM alembic_version;'
```

Bu `<` misoli **Bash** uchun; PowerShell’da Git Bash yoki WSL terminalini ishlating,
binary dumpni `Get-Content` orqali pipe qilmang. Tanlangan haqiqiy dump nomini yozing.
Jadvallar va eski IDlar tekshirilsin; ishlayotgan `crm` bazasiga mashq restore qilmang.
Haqiqiy avariyada appni to‘xtatish, tanlangan restore nuqtasi va undan keyingi
yozuvlarning yo‘qolishini baholash alohida qaror. Kod rollbacki va DB restore bir ish emas.

## Chegaralar

Email verification, parol tiklash, MFA, billing va kompaniya uchun self-service
register hozir yo‘q; bular 20-dars CRM kontraktiga kirmaydi. TLS, off-server backup,
restore sinovi va serverdagi GitHub Secrets sizning muhitingizda yakunlanadi.
Paketdagi test o‘tishi sizning serveringizda deploy bajarilganini bildirmaydi.
