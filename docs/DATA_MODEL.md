# مدل داده و ERD سامانه NOX Café

## 1. اصول طراحی

- کلید اصلی همه موجودیت‌ها UUID است تا شناسه‌های قابل حدس در URL افشا نشوند.
- زمان‌ها به UTC ذخیره می‌شوند؛ منطقه زمانی روی Cafe/Branch تعیین می‌شود.
- پول با عدد صحیح در کوچک‌ترین واحد قراردادی پروژه ذخیره می‌شود؛ در این محصول واحد پایه تومان است.
- تمام جداول tenant-owned دارای `cafe_id` مستقیم یا رابطه‌ای قطعی و قابل کنترل هستند.
- رکوردهای مالی، رخدادهای سفارش و گردش موجودی حذف فیزیکی نمی‌شوند.
- نام فیلدها در این سند مفهومی‌اند؛ نام نهایی در پیاده‌سازی با convention جنگو یکسان‌سازی می‌شود.

## 2. موجودیت‌های مرکزی و روابط

### هویت و دسترسی
- **User**: شماره موبایل نرمال‌شده، رمز هش‌شده، وضعیت فعال، زمان‌های ایجاد/آخرین ورود.
- **CentralAdmin**: رابطه یک‌به‌یک با User و وضعیت 2FA؛ دسترسی مرکزی فقط از این مسیر/مجوزهای مرکزی صادر می‌شود.
- **CafeMembership**: اتصال User به Cafe، وضعیت عضویت، نقش پایه و تاریخ عضویت.
- **Role / Permission / RolePermission**: نقش‌های قابل تنظیم و مجوزهای جزئی.
- **MembershipBranch**: محدودکردن عضویت به شعب مشخص؛ عضویت بدون محدودیت شعبه می‌تواند دسترسی به همه شعب مجاز کافه داشته باشد.

### Tenant و اشتراک
- **Cafe**: نام، slug یکتا، وضعیت تأیید/فعالیت، اطلاعات تماس، timezone، تنظیمات عمومی.
- **TenantDomain**: hostname یکتا، نوع دامنه، وضعیت تأیید و primary بودن.
- **Branch**: کافه مالک، نام، کد شعبه، آدرس، timezone اختیاری و وضعیت.
- **Plan**: نام، قیمت جاری، مدت، فعال بودن.
- **PlanEntitlement**: کلید قابلیت، نوع مقدار و مقدار محدودیت.
- **CafeSubscription**: کافه، پلن، تاریخ شروع/پایان، وضعیت، snapshot قیمت/مدت/قابلیت‌ها.
- **SubscriptionPayment**: مبلغ، روش حضوری/کارت‌به‌کارت، وضعیت تأیید، شناسه پیگیری/توضیح، تأییدکننده.
- **SubscriptionEvent**: تمدید، تعلیق، فعال‌سازی، تغییر پلن و عامل انجام‌دهنده.

### منو و موجودی
- **MenuTheme**: قالب قابل استفاده و وضعیت انتشار.
- **CafeMenuSettings**: قالب فعال و تنظیمات نمایش هر کافه.
- **Category**: دسته‌بندی متعلق به کافه، ترتیب و وضعیت نمایش.
- **Product**: نام، توضیح، تصویر، قیمت پایه، فعال/موجود بودن، دسته‌بندی و شعبه/دامنه انتشار.
- **ProductBranchAvailability**: قیمت یا موجودی قابل فروش در هر شعبه، در صورت تفاوت شعب.
- **Ingredient**: ماده اولیه، واحد پایه، هشدار حداقل موجودی.
- **StockLocation**: انبار یک شعبه.
- **StockBalance**: موجودی جاری هر ماده در هر انبار؛ مقدار آن با گردش‌ها تطبیق داده می‌شود.
- **RecipeItem**: رابطه محصول و ماده اولیه، مقدار مصرف برای یک واحد محصول.
- **InventoryMovement**: گردش تغییرناپذیر موجودی شامل نوع، مقدار مثبت/منفی، مرجع، کاربر و زمان.
- **InventoryCount**: شمارش دوره‌ای و اختلاف ثبت‌شده.

### میز، سفارش و آشپزخانه
- **CafeTable**: شعبه، شماره/کد، ظرفیت، وضعیت فعال.
- **TableSession**: بازه اشغال واقعی میز، زمان شروع/پایان.
- **Order**: کافه، شعبه، میز، شماره سفارش، وضعیت سفارش، وضعیت پرداخت مشتق‌شده/خلاصه، کلید idempotency، مبالغ، زمان‌ها.
- **OrderItem**: محصول مرجع اختیاری، نام و قیمت snapshot، تعداد، تخفیف، مبلغ نهایی.
- **OrderEvent**: تغییر وضعیت و actor، زمان و توضیح.
- **KitchenTicket**: صف آماده‌سازی و وضعیت نمایش/رسیدگی سفارش.
- **WaiterCall**: درخواست گارسون، میز، وضعیت و زمان رسیدگی.

### رزرو
- **BusinessHours**: روز هفته و یک یا چند بازه کاری برای شعبه.
- **BusinessClosure**: تعطیلی یا استثنای تاریخ مشخص.
- **Reservation**: شعبه، مشتری/نام مهمان، موبایل، تعداد نفرات، بازه زمانی، وضعیت pending/approved/rejected، میز یا ظرفیت تخصیص‌یافته.
- **ReservationEvent**: تاریخچه تصمیم مدیر و تغییر وضعیت.

### پرداخت و صندوق
- **CustomerPayment**: سفارش، مبلغ، روش cash/card_terminal، ثبت‌کننده و زمان.
- **PaymentAdjustment**: اصلاح یا برگشت ثبت مالی با دلیل و مرجع به رکورد اصلی؛ حذف تراکنش اصلی ممنوع.
- **CashShift**: شعبه، صندوق‌دار، مبلغ افتتاحیه، زمان شروع/پایان و مبلغ شمارش‌شده.
- **CashMovement**: دریافت/پرداخت صندوق، نوع، مبلغ، مرجع سفارش/پرداخت/اصلاح و ثبت‌کننده.
- **CashClosing**: جمع مورد انتظار، مبلغ شمارش‌شده، اختلاف و توضیح بستن صندوق.

### مشتری و وفاداری
- **CustomerProfile**: هویت مشتری در محدوده یک کافه، شماره موبایل نرمال‌شده اختیاری، نام و تنظیمات رضایت.
- **CustomerAccountLink**: اتصال اختیاری پروفایل به User برای تاریخچه چنددستگاهی.
- **LoyaltyAccount**: امتیاز قابل استفاده و سطح فعلی.
- **LoyaltyLedger**: امتیازهای earned/redeemed/adjusted به‌صورت append-only.
- **LoyaltyTier**: نام سطح و آستانه امتیاز.
- **Reward**: پاداش و قواعد مصرف.
- **Discount**: تخفیف عمومی یا اختصاصی، بازه اعتبار و محدودیت استفاده.
- **DiscountRedemption**: ثبت استفاده از تخفیف و سفارش مرتبط.

### اعلان، گزارش و عملیات
- **InAppNotification**: گیرنده، کافه، متن، نوع، read_at و مرجع.
- **NotificationDelivery**: کانال، provider، وضعیت ارسال، تعداد تلاش و خطا.
- **AuditLog**: actor، tenant، action، object type/id، زمان، IP در صورت مجاز بودن و metadata پالایش‌شده.
- **ReportJob**: نوع گزارش، بازه، وضعیت تولید و مسیر فایل.
- **BackupRun**: زمان شروع/پایان، وضعیت، محل نسخه، checksum و نتیجه آزمون سلامت.

## 3. ERD سطح دامنه

نمودار زیر روابط اصلی را نشان می‌دهد؛ جداول رویداد/تنظیمات جزئی برای خوانایی در بخش متنی فهرست شده‌اند.

```mermaid
erDiagram
    USER ||--o{ CAFE_MEMBERSHIP : joins
    CAFE ||--o{ CAFE_MEMBERSHIP : has
    CAFE ||--o{ BRANCH : operates
    CAFE ||--o{ TENANT_DOMAIN : owns
    CAFE ||--o{ CAFE_SUBSCRIPTION : subscribes
    PLAN ||--o{ CAFE_SUBSCRIPTION : selected
    PLAN ||--o{ PLAN_ENTITLEMENT : defines
    CAFE_SUBSCRIPTION ||--o{ SUBSCRIPTION_PAYMENT : paid_by
    CAFE_MEMBERSHIP }o--o{ ROLE : assigned

    CAFE ||--o{ CATEGORY : defines
    CATEGORY ||--o{ PRODUCT : contains
    CAFE ||--o{ PRODUCT : owns
    BRANCH ||--o{ PRODUCT_BRANCH_AVAILABILITY : configures
    PRODUCT ||--o{ PRODUCT_BRANCH_AVAILABILITY : available_at
    BRANCH ||--o{ CAFE_TABLE : contains
    CAFE_TABLE ||--o{ TABLE_SESSION : hosts

    BRANCH ||--o{ STOCK_LOCATION : has
    STOCK_LOCATION ||--o{ STOCK_BALANCE : stores
    INGREDIENT ||--o{ STOCK_BALANCE : measured
    PRODUCT ||--o{ RECIPE_ITEM : consumes
    INGREDIENT ||--o{ RECIPE_ITEM : used_in
    INGREDIENT ||--o{ INVENTORY_MOVEMENT : moves
    STOCK_LOCATION ||--o{ INVENTORY_MOVEMENT : records

    CAFE ||--o{ CUSTOMER_PROFILE : knows
    CUSTOMER_PROFILE ||--o{ RESERVATION : requests
    BRANCH ||--o{ RESERVATION : receives
    CAFE_TABLE o|--o{ RESERVATION : assigned

    BRANCH ||--o{ CUSTOMER_ORDER : receives
    CAFE_TABLE o|--o{ CUSTOMER_ORDER : serves
    CUSTOMER_PROFILE o|--o{ CUSTOMER_ORDER : places
    CUSTOMER_ORDER ||--|{ ORDER_ITEM : contains
    PRODUCT o|--o{ ORDER_ITEM : snapshots
    CUSTOMER_ORDER ||--o{ ORDER_EVENT : changes
    CUSTOMER_ORDER ||--o| KITCHEN_TICKET : queues
    CUSTOMER_ORDER ||--o{ CUSTOMER_PAYMENT : paid
    CUSTOMER_PAYMENT ||--o| CASH_MOVEMENT : posts

    BRANCH ||--o{ CASH_SHIFT : opens
    CASH_SHIFT ||--o{ CASH_MOVEMENT : records
    CUSTOMER_PROFILE ||--o| LOYALTY_ACCOUNT : owns
    LOYALTY_ACCOUNT ||--o{ LOYALTY_LEDGER : tracks
    CAFE ||--o{ AUDIT_LOG : audits
```

## 4. محدودیت‌های دیتابیس مهم

قیود زیر باید در مدل Django و تا حد ممکن در خود دیتابیس اعمال شوند:

- `Cafe.slug` یکتا و `TenantDomain.hostname` یکتا.
- `CafeMembership` روی (cafe_id, user_id) یکتا.
- `Branch` روی (cafe_id, branch_code) یکتا.
- `CafeTable` روی (branch_id, table_number) یکتا.
- `Category` روی (cafe_id, name) یا slug یکتا، طبق سیاست نام‌گذاری.
- `Product` و Category باید متعلق به یک Cafe باشند؛ اتصال cross-tenant ممنوع.
- `StockBalance` روی (stock_location_id, ingredient_id) یکتا.
- `RecipeItem` روی (product_id, ingredient_id) یکتا.
- `Order` روی (cafe_id, idempotency_key) یکتا؛ کلید برای درخواست‌های مهمان نیز الزامی.
- `Order` شماره نمایشی در هر شعبه یکتا باشد.
- `InventoryMovement` مرجع مصرف سفارش/قلم را با constraint یکتا محافظت کند.
- `CustomerPayment` مبلغ مثبت و روش پرداخت از مجموعه مجاز باشد.
- `LoyaltyLedger` دارای مرجع idempotent برای جلوگیری از اعطای امتیاز دوباره باشد.
- مقدارها و بازه‌های زمانی نامعتبر با CheckConstraint/اعتبارسنجی دامنه رد شوند.

قیود مرکب بین Tenantها گاهی به کلید خارجی مرکب نیاز دارند که Django به‌صورت عمومی در همه سناریوها ساده ارائه نمی‌کند. در این نقاط، سرویس دامنه‌ای، constraintهای قابل پیاده‌سازی، و تست‌های cross-tenant باید با هم استفاده شوند؛ صرف وجود دو ForeignKey کافی نیست.

## 5. وضعیت‌ها و چرخه عمر

### سفارش
`new → preparing → ready → delivered`  
از وضعیت‌های مجاز، انتقال به `cancelled` فقط با مجوز مشخص و ثبت OrderEvent انجام می‌شود. پرداخت مستقل است.

### رزرو
`pending → approved | rejected`  
رزرو pending ظرفیت قطعی نمی‌گیرد. تأیید با قفل ظرفیت و کنترل هم‌پوشانی انجام می‌شود.

### درخواست گارسون
`new → in_progress → completed`

### اشتراک
`pending_payment → active → expired | suspended | cancelled`  
فعال‌سازی فقط پس از تأیید پرداخت حضوری/کارت‌به‌کارت یا ثبت تصمیم مجاز مدیر انجام می‌شود.

### صندوق
`open → closing → closed`  
پس از بسته‌شدن، اصلاح فقط با رویداد اصلاحی مجاز و audit انجام می‌شود.

## 6. نکات طراحی نیازمند تثبیت پیش از پیاده‌سازی

1. آیا قیمت محصول در همه شعب یکسان است یا هر شعبه می‌تواند قیمت مستقل داشته باشد؟ مدل ProductBranchAvailability برای پشتیبانی از هر دو حالت در نظر گرفته شده است.
2. روش بهای تمام‌شده مواد اولیه باید انتخاب شود؛ پیشنهاد نسخه اول میانگین موزون است.
3. باید مشخص شود سفارش ثبت‌شده بلافاصله موجودی را کم می‌کند یا ابتدا مواد را رزرو و در زمان تحویل قطعی می‌کند. پیشنهاد اولیه: ثبت مصرف در زمان پذیرش سفارش و ثبت برگشت اصلاحی برای لغو مجاز.
4. سیاست نگهداری شماره موبایل مشتری و رضایت پیامکی باید با الزامات حریم خصوصی بازار هدف تطبیق داده شود.
5. ظرفیت رزرو باید بر اساس میزهای مشخص باشد یا ظرفیت کلی سالن؛ مدل امکان تخصیص میز یا ظرفیت را فراهم می‌کند، اما سیاست محصول باید یکسان‌سازی شود.

## 7. ایندکس‌های پیشنهادی

- تمام ForeignKeyها و `cafe_id` / `branch_id`
- Order بر اساس (branch_id, status, created_at)
- Reservation بر اساس (branch_id, starts_at, status)
- InventoryMovement بر اساس (stock_location_id, ingredient_id, created_at)
- CustomerPayment بر اساس (branch_id, created_at, method)
- InAppNotification بر اساس (recipient_id, read_at, created_at)
- AuditLog بر اساس (cafe_id, created_at) و (actor_id, created_at)

ایندکس‌های نهایی پس از بررسی Queryهای واقعی و `EXPLAIN ANALYZE` روی PostgreSQL تنظیم می‌شوند.
