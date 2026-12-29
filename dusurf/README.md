# dusurf

Нативная оболочка браузера под DunitOS x86_64. Используются Rust nightly, no_std + alloc, Dunit Rust SDK, ARGB-окно Dunit-WM, шрифт системы и dunit_svg. Нужен оконный менеджер для запуска процесса. Qt, GTK и Wayland не требуются.

В этой сборке ещё нет порта WPE WebKit. Ввод адреса или запроса формирует URL локально. Приложение не отправляет запросов в сеть и не отображает веб-страницы. История содержит введённые адреса текущего сеанса.

## Запуск демонстрации

Live ISO предназначен для QEMU с BIOS и обычной VGA. Пример для Linux без KVM

```sh
qemu-system-x86_64 -machine q35,accel=tcg -cpu max -smp 2 -m 1024 \
  -nic none -boot d -cdrom dusurf-dunit-live.iso -no-reboot \
  -device VGA,vgamem_mb=32,edid=on,xres=1440,yres=900
```

В демонстрации используется собственный профиль на основе штатного light-desktop.toml, со скруглениями, обоями Alpine и автозапуском dusurf. Фон виден через настоящее прозрачное окно. Файл alpine.jpg создан генератором изображений для демонстрации, обои принадлежат рабочему столу. Менять фон в установленной системе для запуска приложения не нужно. Дистрибутив и штатный gui_browser не модифицируются.

## Управление

* Ctrl+T, Ctrl+Tab, Ctrl+W открывают, переключают и закрывают вкладки.
* Ctrl+L открывает ввод адреса, даже если его убрали с панели. Alt+Left, Alt+Right и Alt+Home управляют навигацией.
* Ctrl+D добавляет адрес в закладки или убирает его. Ctrl+B открывает закладки, Ctrl+H открывает историю.
* Плюс под поиском добавляет адрес быстрого доступа. Плюс в строке вкладок открывает вкладку.
* Ctrl+, или карандаш открывает оформление. В редакторе панелей плюс добавляет кнопку, галочка убирает, стрелка сдвигает её. Esc закрывает редактор.
* F5 или Ctrl+R перечитывает /persist/config/dusurf.toml. Образец находится в assets/default.toml. Изменения в интерфейсе записываются при каждом действии, TOML сериализуется заново без комментариев. Ошибка разбора оставляет текущую конфигурацию. При старте с ошибкой загружаются стандартные параметры. В Live без постоянного раздела настройки остаются до перезагрузки ОС.
* Панели поддерживают до шести боковых действий, адресная строка размещается только вверху. Можно сохранить четыре быстрых ссылки, 32 закладки и открыть до 24 вкладок.

## Сборка

Проверено с DunitOS d5b2f9cc5ac157a24132929414e6e201c3fa940e, Dunit-WM 12d77026e72b013d04a655b91c6554957f420747, rustc nightly 1.103.0 (543beefeb) и QEMU 10.0.13. Требуются зависимости сборки DunitOS, включая Rust nightly с rust-src, LLVM tools, NASM, LLD, GCC, xorriso, mtools, dosfstools и Python 3.

```sh
git clone https://github.com/DunitOS/dunit-os.git ../dunit-os
export DUNIT_OS="$(realpath ../dunit-os)"
git -C "$DUNIT_OS" checkout d5b2f9cc5ac157a24132929414e6e201c3fa940e
git -C "$DUNIT_OS" submodule update --init --recursive
cargo test --manifest-path tests/Cargo.toml
tools/build.sh
(cd "$DUNIT_OS" && make iso-dwm)
tools/demo.sh
```

Из каталога dusurf запускайте tools/build.sh, который копирует крейт в DUNIT_OS/build/dusurf для подключения SDK из дерева ОС и проверяет ELF через tools/check_userspace_elf.py. Готовое приложение находится в build/dusurf/overlay/app/dusurf относительно корня ОС. tools/demo.sh создаёт отдельный build/dusurf/dusurf.iso без установщика, используя уже собранное ядро и приложения DWM.
