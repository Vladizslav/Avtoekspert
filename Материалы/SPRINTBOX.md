# Автоэксперт на VPS Sprintbox

Версия 3. Инструкция для владельца сервера с обычным Nginx, Ubuntu 24.04 x86-64, Python 3.12 и systemd. Приложение слушает только 127.0.0.1:8751. Для него не нужно открывать новый порт в панели провайдера. Все модели уже в архиве. Видеокарта для запуска не требуется.

Для защиты лучше оставить Windows-версию на ноутбуке и взять с собой Demo.html и ролик. Веб-версия добавляет доступ с других устройств. Она не зависит от включённого домашнего компьютера. Если на сервере пока есть только HTTP по IP, начните с раздела 2. Не передавайте фотографии и пароли через открытый HTTP.

## 1. Подготовка сервера

Здесь и далее замените USER, HOST и demo.example.org своими значениями. На компьютере с Windows откройте PowerShell в папке с архивом. Перенесите только Site_v3.zip, без полного архива курсовой.

~~~
scp Site_v3.zip USER@HOST:~/Site_v3.zip
ssh USER@HOST
~~~

В терминале сервера проверьте систему, ресурсы и занятость порта. Не отправляйте другим людям полный вывод конфигурации Nginx, содержимое файлов с паролями или SSH-ключи.

~~~
cat /etc/os-release
uname -m
python3 --version
free -h
df -h /opt
sudo ss -ltn 'sport = :8751'
sudo nginx -t
ls -l /etc/nginx/sites-enabled/
~~~

Если сервер использует Docker для Nginx, другую ОС, панель с автогенерацией конфигов или уже занят порт 8751, приведённый пример нужно адаптировать. Для размещения рядом с существующими сервисами сначала проверьте запас памяти под нагрузкой. Начальная конфигурация использует один процесс Gunicorn. Каждая дополнительная копия загружает модели в память.

Ниже команды первой установки. Проверьте, что /opt/autoexpert, /etc/autoexpert.env и одноимённая служба ещё не используются. При конфликте не заменяйте файлы работающего проекта. Не распаковывайте архив в каталог, доступный из браузера.

~~~
sudo apt-get update
sudo apt-get install -y python3-venv unzip curl
unzip -t ~/Site_v3.zip
sudo useradd --system --user-group --home-dir /opt/autoexpert --no-create-home --shell /usr/sbin/nologin autoexpert
sudo install -d -o root -g autoexpert -m 0750 /opt/autoexpert
sudo unzip -n ~/Site_v3.zip -d /opt/autoexpert
sudo chown -R root:autoexpert /opt/autoexpert
sudo chmod -R u=rwX,g=rX,o= /opt/autoexpert
sudo python3 -m venv /opt/autoexpert/.venv
sudo /opt/autoexpert/.venv/bin/python -m pip install -r /opt/autoexpert/requirements.txt
sudo install -m 0644 /opt/autoexpert/autoexpert.service /etc/systemd/system/autoexpert.service
sudo systemctl daemon-reload
~~~

## 2. Быстрая проверка без домена через SSH

Не трогает Nginx. Открыть можно только с клиентского компьютера через SSH. Выполните на VPS.

~~~
echo 'AUTOEXPERT_ORIGIN=http://127.0.0.1:8751' | sudo tee /etc/autoexpert.env
sudo systemctl enable --now autoexpert
sudo systemctl status autoexpert --no-pager
curl -fsS http://127.0.0.1:8751/healthz
~~~

Подождите несколько секунд до загрузки моделей. Нормальный ответ — OK. Затем в отдельном PowerShell на своём компьютере выполните команду и оставьте окно открытым.

~~~
ssh -N -L 127.0.0.1:8751:127.0.0.1:8751 USER@HOST
~~~

Откройте http://127.0.0.1:8751/ именно по этому адресу. При использовании другого адреса загрузка будет отклонена. Попробуйте отправить 26.jpg из папки examples комплекта Windows. Ожидаемый результат — три области и около 42,4 % кадра. Для завершения туннеля нажмите Ctrl+C. Служба на VPS продолжит работать. Для доступа по ссылке переходите к разделу 3.

## 3. Подключение к действующему HTTPS-сайту

Подходящий адрес — https://demo.example.org/autoexpert/ . Укажите свой реальный домен. Если действующего сайта с HTTPS нет, сначала настройте DNS и сертификат для своего домена, используя [инструкцию Certbot для Nginx](https://certbot.eff.org/instructions?os=snap&ws=nginx). Не заменяйте весь файл действующего сайта конфигурацией из архива.

В AUTOEXPERT_ORIGIN записывается только схема и имя хоста, без /autoexpert/ и без завершающего слеша. При нестандартном публичном порте добавьте его в адрес. Пользуйтесь тем же доменом в браузере. Вместо SSH-проверки после этого используйте HTTPS.

~~~
echo 'AUTOEXPERT_ORIGIN=https://demo.example.org' | sudo tee /etc/autoexpert.env
sudo systemctl restart autoexpert
sudo apt-get install -y apache2-utils
sudo htpasswd -B -c /etc/nginx/autoexpert.htpasswd viewer
sudo chown root:www-data /etc/nginx/autoexpert.htpasswd
sudo chmod 0640 /etc/nginx/autoexpert.htpasswd
~~~

Команда htpasswd с флагом -c создаёт новый файл и перезапишет существующий. Применяйте её только при первой установке и только для отдельного нового файла. При последующей смене пароля или добавлении пользователя уберите -c. Группа www-data должна совпадать с группой рабочего процесса Nginx.

В стандартной Ubuntu файлы /etc/nginx/conf.d/*.conf подключаются в блоке http. Проверьте это в /etc/nginx/nginx.conf. В другом окружении limits.conf нужно подключить один раз внутри http, вне server. Перед правкой проверьте, что путь /autoexpert/ и переменные зон autoexpert_* свободны.

~~~
sudo install -m 0644 /opt/autoexpert/limits.conf /etc/nginx/conf.d/autoexpert-limits.conf
sudo install -m 0644 /opt/autoexpert/locations.conf /etc/nginx/snippets/autoexpert.conf
~~~

Выберите реальный конфиг существующего сайта, который соответствует server_name и listen 443. Замените YOUR_SITE ниже. Сохраните резервную копию вне sites-enabled, чтобы Nginx не прочитал её как второй сайт.

~~~
SITE=/etc/nginx/sites-available/YOUR_SITE
BACKUP=/root/autoexpert-before-$(date +%Y%m%d-%H%M%S).conf
sudo cp -L "$SITE" "$BACKUP"
echo "$BACKUP"
sudoedit "$SITE"
~~~

Внутрь нужного HTTPS-блока server, рядом с другими location, добавьте ровно одну строку. Не помещайте её внутрь другого location или в блок, который перенаправляет HTTP на HTTPS.

~~~
include /etc/nginx/snippets/autoexpert.conf;
~~~

Проверьте синтаксис и примените конфигурацию только при успехе.

~~~
sudo nginx -t && sudo systemctl reload nginx
curl -I https://demo.example.org/autoexpert/
curl -u viewer https://demo.example.org/autoexpert/healthz
~~~

Ожидаются 401 без авторизации и OK после ввода пароля. Проверьте и главную страницу существующего сайта. Никаких исходных данных курсовой на сервер не переносится. На веб-странице посетитель сразу выбирает собственное фото. Запросы передаются в локальный Gunicorn, адрес /autoexpert/ должен заканчиваться слешем.

### Доступ для комиссии или для всех

По умолчанию нужен логин viewer и заданный вами пароль. Для защиты этого обычно достаточно. Можно создать отдельные логины через htpasswd без флага -c. Если владелец решит открыть сервис всем, после проверки HTTPS, ограничений, условий использования моделей и правил обработки фотографий в /etc/nginx/snippets/autoexpert.conf можно заменить обе строки auth_basic и auth_basic_user_file на одну строку auth_basic off; . Повторите nginx -t и reload. Убедитесь, что сервер справляется с нагрузкой. Это изменяет доступ только к /autoexpert/.

Сервер проверяет тип и размер изображения и разрешает JPEG, PNG и WebP до 15 МБ и 25 мегапикселей. Приложение обрабатывает данные в памяти без галереи. Nginx может временно буферизовать тело запроса на диске и вести обычные журналы HTTP. Не обещайте посетителям абсолютную анонимность. Перед загрузкой желательно скрыть лица и номера. Если нужен публичный сервис, опишите правила обработки данных для посетителей и проверьте права на используемые модели.

## 4. Работа после перезагрузки и устранение ошибок

~~~
sudo systemctl is-enabled autoexpert
sudo systemctl is-active autoexpert
sudo journalctl -u autoexpert -n 50 --no-pager
sudo systemctl restart autoexpert
curl -fsS http://127.0.0.1:8751/healthz
~~~

- 401 означает, что требуется логин и пароль.
- 403 при загрузке — проверьте точное совпадение HTTPS-домена и порта с AUTOEXPERT_ORIGIN, затем перезапустите службу.
- 413 — превышен лимит. Уменьшите фотографию.
- 422 — проверьте формат, размеры и читаемость снимка.
- 429 — сработал лимит запросов или соединений. Дайте очереди освободиться.
- 502 или 504 — проверьте состояние службы, локальный healthz, журнал и наличие свободной памяти. Входящий порт 8751 открывать не нужно.
- Главная страница работает, но нет анализа — откройте адрес через HTTPS с /autoexpert/ в конце. Не открывайте index.html как файл.

В комплекте systemd задаёт запуск после перезагрузки и восстановление при сбое. Бесперебойная работа зависит также от питания, памяти, доступности VPS и срока сертификата. Переустанавливать приложение при каждом входе по SSH не нужно.

## 5. Откат

До изменения конфигурации сохраните путь к резервной копии из раздела 3. Если после правки другие сайты не менялись, восстановите сохранённый конфиг. Если были другие правки, уберите только добавленную строку include из HTTPS-блока. После успешного nginx -t и перезагрузки Nginx можно остановить службу.

~~~
sudoedit /etc/nginx/sites-available/YOUR_SITE
sudo nginx -t && sudo systemctl reload nginx
sudo systemctl disable --now autoexpert
~~~

Если больше не нужны лимиты, после удаления include приложения перенесите созданный вами autoexpert-limits.conf из conf.d в резервную папку и снова проверьте конфигурацию. Не удаляйте каталоги других проектов.

## 6. GitHub

Для одной защиты проще передать релиз по SCP. Доступ к GitHub Actions и секретам не требуется. Один файл больше 100 MiB в обычном GitHub-репозитории не принимается. Если позже понадобится автоматизация, версионируйте серверный код отдельно, а модели и архивы собирайте в приватный релиз. Не добавляйте в Git ключи SSH, файл htpasswd, содержимое /etc/autoexpert.env или снимки посетителей. Не используйте чужой рабочий процесс автоматической публикации без проверки путей назначения.

## Документация

- [Nginx и передача запросов](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)
- [Nginx и авторизация](https://nginx.org/en/docs/http/ngx_http_auth_basic_module.html)
- [Ограничение частоты запросов](https://nginx.org/en/docs/http/ngx_http_limit_req_module.html)
- [Параметры Gunicorn](https://gunicorn.org/reference/settings/)
- [Службы systemd](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)
- [Рекомендации OWASP по загрузке файлов](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html)
- [Большие файлы на GitHub](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)

