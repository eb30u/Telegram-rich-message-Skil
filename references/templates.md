# راهنمای ۳۱ قالب فارسی

برای ۹ قالب مخصوص بازی، [راهنمای خبر فارسی‌ساز، انتخاب عکس و ادغام فایل](game-posts.md) را ببینید. [گالری آفلاین](../assets/gallery.html#game-story) شامل ۲۲ قالب عمومی و ۹ نمونهٔ بازی با جایگاه انتخاب تصویر است.

برای مشاهدهٔ نمونه‌ها و کپی یا ذخیرهٔ کد، [گالری آفلاین](../assets/gallery.html) را از بستهٔ اسکیل در مرورگر باز کنید. ظاهر پیام تقریبی است.

هر فایل یک شیء `InputRichMessage` است. آن را در فیلد `rich_message` قرار دهید. برای ویرایش متن، شکل پیام و فایل‌های پیوست را دوباره با هم بفرستید. در نمونه‌های زیر شناسهٔ چت و اطلاعات پیام‌ها آزمایشی‌اند.

```sh
python scripts/rich_message.py --list
python scripts/rich_message.py --template weekly --sample-files --chat-id 123
python scripts/rich_message.py --template motion --sample-files --chat-id 123
python scripts/rich_message.py --template collage --chat-id 123 --sample-files
python scripts/rich_message.py --template slideshow --chat-id 123 --sample-files
python scripts/rich_message.py --template travel --chat-id 123 --edit 42
python scripts/rich_message.py --template draft --chat-id 123 --draft-id 7
```

## چهار نمونه با فایل آماده

| قالب | محتوای پیام | فایل‌های داخل بسته |
|---|---|---|
| [weekly](../assets/templates/weekly.json) | گزارش بازبینی ۱۲۰ صفحه با نمودار، جدول بازشو و آمار روزانه | [نمودار](../assets/sample/pages.png) با نام `chart` و [داده‌ها](../assets/sample/pages.csv) با نام `data` |
| [motion](../assets/templates/motion.json) | آموزش حالت شب با انیمیشن بی‌صدا | [انیمیشن](../assets/sample/night.mp4) با نام `night_mode_demo` |
| [collage](../assets/templates/collage.json) | کلاژ خانهٔ بروجردی‌ها در کاشان | [حیاط](../assets/sample/yard.jpg) `yard`، [سقف](../assets/sample/ceiling.jpg) `ceiling` و [ویدئوی شمسه](../assets/sample/rosette.mp4) `rosette` |
| [slideshow](../assets/templates/slideshow.json) | اسلایدشوی بازار تهران و نقشه | [راسته](../assets/sample/passage.jpg) `passage`، [خشکبار](../assets/sample/nuts.jpg) `nuts`، [فرش‌ها](../assets/sample/carpets.jpg) `carpets` و [ویدئوی نقش فرش](../assets/sample/weave.mp4) `weave` |

هر دو ویدئو شش‌ثانیه‌ای و بی‌صدا هستند. عکس‌ها و ویدئوها را در یک درخواست همراه پیام بفرستید. نام هر پیوست در `SAMPLE_FILES` با نام بعد از `attach://` یکسان است. هنگام استفاده از عکس‌ها بخش «عکاس‌ها و مجوزها» را نگه دارید. [منابع تصاویر](../assets/sample/CREDITS.md)

## قالب‌های مدیادار دیگر

در ستون آخر، نام‌های کوتاه را هنگام آپلود به فایل‌های خودتان وصل کنید. مقادیر `fileid_…` را با شناسهٔ واقعی گرفته‌شده از همان ربات عوض کنید. نشانی‌های `example.org` صرفاً نمونه‌اند.

| قالب | کاربرد | ورودی لازم |
|---|---|---|
| [book](../assets/templates/book.json) | فصل داستان و تصویر پایان فصل زیر اسپویلر | `chapter_pdf` و `chapter_art` |
| [course](../assets/templates/course.json) | ویدئوی درس، جزوه و فهرست تمرین | `lesson_video` و `lesson_pdf` |
| [cinema](../assets/templates/cinema.json) | نمایش ویدئو از ثانیهٔ پنجم با کاور مستقل | `clip`، `poster` و تصویر کوچک JPEG به نام `thumb` |
| [podcast](../assets/templates/podcast.json) | پادکست، جلد و بخشی از گفت‌وگو | `episode_cover` و `episode_audio` |
| [voice](../assets/templates/voice.json) | پیام صوتی با متن و دو دکمهٔ پاسخ | `voice_note` و پردازش پاسخ دکمه‌ها |
| [portfolio](../assets/templates/portfolio.json) | کلاژ دو عکس و یک ویدئو | `project_photo_yard`، `project_photo_brick` و `project_clip` |
| [travel](../assets/templates/travel.json) | اسلایدشو و نقشهٔ پیاده‌روی | سه شناسهٔ عکس ذخیره‌شده |
| [delivery](../assets/templates/delivery.json) | رسید سفارش و دکمهٔ کپی کد | `package_photo`، `delivery_note` و شناسهٔ ویدئو |
| [lecture](../assets/templates/lecture.json) | درس Markdown با فرمول، جدول و جواب مخفی | `board` و `worksheet` |
| [story](../assets/templates/story.json) | روایت صوتی با دو اسلاید و بازگشت به عنوان | `sky`، `rain` و `reading` |
| [links](../assets/templates/links.json) | پخش ویدئو از وب و دکمهٔ راهنما | نشانی عمومی مستقیم ویدئو و لینک راهنما |

## قالب‌های متنی و تعاملی

| قالب | کاربرد |
|---|---|
| [digest](../assets/templates/digest.json) | مرور کتاب با Markdown، نقل‌قول، پاورقی و فهرست کارها |
| [release](../assets/templates/release.json) | معرفی نسخه با قطعه‌کد، ارجاع داخلی و نقل‌قول بازشو |
| [progress](../assets/templates/progress.json) | پیشرفت کار، کادرهای انتخاب و دکمهٔ غیرفعال |
| [quiz](../assets/templates/quiz.json) | پرسش چندگزینه‌ای با راهنمای بازشو و callback |
| [workshop](../assets/templates/workshop.json) | زمان محلی، مینی‌اپ و ورود با دامنهٔ تنظیم‌شده |
| [share](../assets/templates/share.json) | جست‌وجوی درون‌خطی در همین گفت‌وگو، گفت‌وگوی دیگر یا مقصد منتخب |
| [draft](../assets/templates/draft.json) | نمایش موقت پیشرفت در چت خصوصی، فقط با `--draft-id` |

## جایگزینی فایل‌ها

```sh
python scripts/rich_message.py --template book --chat-id 123 --part chapter_pdf=chapter.pdf --part chapter_art=cover.jpg
```

برای شخصی‌سازی یک نسخه از JSON را ذخیره کنید و مسیرش را به‌جای `--template book` بدهید. در HTML و Markdown شناسهٔ داخل `tg://` باید با `media[].id` برابر باشد. مقدار بعد از `attach://` نام بخش آپلود است. برای ارسال مجدد، اگر شناسهٔ فایل در اختیار دارید، خود `attach://…` را با آن شناسه عوض کنید. برای بلوک‌های JSON فایل داخل خود بلوک تعریف می‌شود.

ابزار بالا فقط ساختار، نام فایل‌ها و اندازهٔ آن‌ها را بررسی می‌کند. درستی نوع فایل و امکان ارسال را با ربات و مقصد مجاز بررسی کنید. پیش از استفاده از دکمه‌ها، پردازش callback، مجوز مینی‌اپ، ورود و حالت درون‌خطی را در ربات واقعی تنظیم کنید. [راهنمای فنی](rich.md) شامل جزئیات اتصال به برنامه است.
