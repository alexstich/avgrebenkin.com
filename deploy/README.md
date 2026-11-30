# Выкладка avgrebenkin.com — на сервере, без GitHub Actions

С 30.11.2026 сайт выкладывается так же, как speak-y.com и Talisi: всё на сервере, GitHub только
хранит код. Workflow `.github/workflows/deploy.yml` оставлен, но отключён (только ручной запуск),
`.github/setup-deploy.sh` — для него же.

## Проверки — общий конвейер `talisi-ci`

Конвейер Talisi (`deploy/ci/ci` в репо facilitator, пользователь `talisi-ci`, rootless Docker, общая
очередь) раз в 5 минут смотрит `main` и ветки открытых PR и ставит статусы коммитов:

| Статус | Что | Блокирует |
|---|---|---|
| `server/links` | `deploy/check-site.py`: каждая своя ссылка (href, src, srcset, og:image, sitemap) ведёт на выкладываемый файл | да |
| `server/research` | `deploy/check-research.sh`: `research/*/src/check.py` — переводы против английского | нет, только отчёт |
| `server/gate` | итог | — |

Настройки — `deploy/ci/` (читаются из `main`, правка действует после вливания). Сразу после пуша:

```bash
ssh -F ~/.ssh/config_hetzner -l talisi-ci hetzner '/srv/talisi-ci/src/deploy/ci/ci run -p avgrebenkin <ветка>'
```

## Выкладка — `deploy/avgrebenkin-release` под admin

Cron раз в минуту: `main` сдвинулся — выложить. Конвейер выкладку не ждёт: скрипт сам берёт коммит
из своего клона, прогоняет `deploy/check-site.py` этого коммита (красная — выкладки нет) и делает
rsync в `/var/www/avgrebenkin.com` с теми же исключениями, что раньше (без `.git*`, `deploy/`,
исходников исследований, `*.py`, `*.md`; без `--delete`). Потом сверяет главную снаружи с
`index.html` коммита. Итог — журнал и Telegram.

```bash
~/avgrebenkin-release/bin/avgrebenkin-release status      # что выложено
~/avgrebenkin-release/bin/avgrebenkin-release history     # журнал
~/avgrebenkin-release/bin/avgrebenkin-release log <n>     # вывод выкладки n
~/avgrebenkin-release/bin/avgrebenkin-release deploy [ref]  # руками; только коммиты из main
~/avgrebenkin-release/bin/avgrebenkin-release rollback    # прошлая успешная
```

Упавший коммит `auto` сам не повторяет — нужен следующий коммит в `main` или `deploy` руками.

### Установка (один раз, под admin)

```bash
R=~/avgrebenkin-release
mkdir -p $R/bin
git clone -q --bare https://github.com/alexstich/avgrebenkin.com.git $R/mirror.git
git --git-dir $R/mirror.git show refs/heads/main:deploy/avgrebenkin-release > $R/bin/avgrebenkin-release
chmod 755 $R/bin/avgrebenkin-release
$R/bin/avgrebenkin-release self-update
# Telegram — необязательно: файл с TELEGRAM_BOT_TOKEN и TELEGRAM_CHAT_ID, права 600
install -m 600 /srv/speaky-web-release/telegram.env $R/telegram.env
( crontab -l; echo '* * * * * $HOME/avgrebenkin-release/bin/avgrebenkin-release auto >> $HOME/avgrebenkin-release/auto.log 2>&1' ) | crontab -
```

И в конвейере, под talisi-ci:

```bash
printf 'repo = "https://github.com/alexstich/avgrebenkin.com.git"\nconfig_dir = "deploy/ci"\n' > ~/.config/talisi-ci/projects/avgrebenkin.toml
```

Статусам нужен доступ токена конвейера к репозиторию (fine-grained, Commit statuses: write).
