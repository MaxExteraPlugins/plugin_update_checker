import ast
import json
import os
import re
import threading
import time
import traceback
from collections import deque
from typing import Any, List

from android.os import Bundle
from java.util import Locale

try:
    from org.telegram.messenger import FileLoader, NotificationCenter
except Exception:
    from org.telegram.messenger import FileLoader
    NotificationCenter = None

from org.telegram.tgnet import TLRPC
from org.telegram.ui import ChatActivity

def _tl_cls_compat(*names):
    from java import jclass as _jc
    for _n in names:
        try:
            _c = _jc(_n)
            if _c is not None:
                return _c
        except Exception:
            pass
    return None


def _tl_new_compat(*names):
    _c = _tl_cls_compat(*names)
    if _c is None:
        return None
    try:
        return _c()
    except Exception:
        return None


from android_utils import log, run_on_ui_thread

try:
    from android_utils import OnClickListener
except Exception:
    OnClickListener = None

from base_plugin import BasePlugin

try:
    from hook_utils import find_class, get_private_field
except Exception:
    find_class = None
    get_private_field = None

try:
    from android.view import View
except Exception:
    View = None

try:
    from android.animation import ValueAnimator
except Exception:
    ValueAnimator = None

try:
    from android.graphics.drawable import GradientDrawable, InsetDrawable
except Exception:
    GradientDrawable = None
    try:
        from android.graphics.drawable import InsetDrawable
    except Exception:
        InsetDrawable = None
from client_utils import (
    PLUGINS_QUEUE,
    RequestCallback,
    get_file_loader,
    get_last_fragment,
    get_messages_controller,
    run_on_queue,
    send_request,
)
from file_utils import get_plugins_dir, list_dir
from ui.alert import AlertDialogBuilder
from ui.bulletin import BulletinHelper
from ui.settings import Divider, Header, Switch, Text

WORK_QUEUE = PLUGINS_QUEUE

try:
    from client_utils import get_connections_manager
except Exception:
    get_connections_manager = None

try:
    from client_utils import get_notification_center
except Exception:
    get_notification_center = None

try:
    from org.telegram.messenger import AndroidUtilities
except Exception:
    AndroidUtilities = None

try:
    from org.telegram.ui.ActionBar import Theme
except Exception:
    Theme = None

try:
    from file_utils import get_cache_dir
except Exception:
    get_cache_dir = None

try:
    from java import dynamic_proxy, jclass
except Exception:
    dynamic_proxy = None
    jclass = None

__id__ = "plugin_update_checker"
__name__ = "Plugin Update Checker"
__description__ = "Checking for updates for your installed plugins from multiple channels."
__author__ = "@itNotMax - @MaxExteraPlugins"
__version__ = "3.4.13"
__icon__ = "MaxExteraPluginsStickers/24"
__min_version__ = "13.1.1"
__app_version__ = ">=12.5.1"
__sdk_version__ = ">=1.4.3.3"

STRINGS = {
    "en": {
        "plugin_name": "Plugin Update Checker",
        "check_button": "Check for updates",
        "auto_check": "Check on startup",
        "auto_check_sub": "Silently check when app starts, notify only if updates found",
        "scan_in_background": "Scan in background",
        "scan_in_background_sub": "Continue an active check when the app is minimized and show results on return",
        "channels_header": "Channels",
        "channels_hint": "Channels separated by spaces",
        "channels_edit": "Change channels",
        "save": "Save",
        "channels_saved": "Channels saved",
        "minimize": "Minimize",
        "minimized_info": "The check continues in the background",
        "show_badge": "Update banner on main screen",
        "show_badge_sub": "Show a banner above the chat list when plugin updates are available",
        "updates_bulletin_msg": "{} available",
        "updates_bulletin_btn": "Open",
        "banner_title": "Plugin updates available",
        "banner_tap_hint": "Tap for details",
        "history_header": "History",
        "open_results": "Open last scan results",
        "no_scan": "No scan performed yet",
        "updates_available": "{} update(s) available",
        "all_up_to_date": "All plugins up to date",
        "no_plugins": "No installed plugins found.",
        "no_channels": "No channels configured.",
"checking_title": "Checking for updates",
        "waiting_connection": "Waiting for connection...",
        "reading_plugins": "Reading installed plugins...",
        "found_plugins": "Found {} plugins. Checking {} channel(s)...",
        "resolving_channel": "Resolving @{}... ({}/{})",
"searching_channel": "Searching files in @{}...",
        "searching_page": "Searching @{}... (page {})",
        "deep_scan_phase": "Scanning history for missing plugins...",
        "deep_scan_channel": "Deep scanning @{}... ({}/{})",
        "deep_scan_page": "Deep scan @{}... (page {})",
        "downloading_files": "Downloading {} file(s)...",
        "downloading_progress": "Downloading {}/{} files...",
        "comparing_versions": "Comparing versions...",
        "done": "Done!",
        "error_comparing": "Error comparing versions",
        "results_title": "Update Check Results",
        "updates_header": "\U0001f504 Updates available ({}):",
        "update_line": "  \u2022 {}",
        "version_line": "    {} \u2192 {}  (@{})",
        "up_to_date_header": "\u2705 Up to date: {} plugin(s)",
        "not_found_header": "\u2753 Not in channels ({}):",
        "not_found_item": "  \u2022 {}",
        "channel_errors_header": "\u26a0\ufe0f Channel errors:",
        "channel_error_item": "  \u26a0\ufe0f @{}: {}",
        "open_in_channel": "Open in channel",
        "close": "Close",
        "ok": "OK",
        "back": "Back",
        "open_plugin_in_channel": "Open plugin in channel",
        "failed_open": "Failed to open message",
        "check_complete": "Check complete",
        "no_plugins_to_check": "No plugins to check.",
        "cancel": "Cancel",
        "check_cancelled": "Check cancelled",
        "tab_updates": "Updates",
        "tab_not_found": "Not found",
        "tab_up_to_date": "Up to date",
        "not_found_hint": "Not found in channels",
        "tab_updates_desc": "Updates are available for these plugins:",
        "tab_updates_empty": "No updates available",
        "tab_not_found_desc": "These plugins were not found in the configured channels. If you know a trusted channel that has one, add it to the plugin settings.",
        "tab_not_found_empty": "All plugins were found in the configured channels",
        "tab_up_to_date_desc": "These plugins are on the latest version:",
        "tab_up_to_date_empty": "All plugins are up to date",
        "ignored_header": "Ignored updates",
        "ignored_manage": "Manage ignored plugins",
        "ignored_none": "No ignored plugins",
        "ignored_summary": "{} plugin(s) ignored",
        "ignored_add": "Add ignored plugin",
        "ignored_hint_id": "Plugin id",
        "ignored_hint_version": "Version (empty = all versions)",
        "ignored_all_label": "all versions",
        "ignored_versions_label": "versions: {}",
        "ignored_empty_list": "Nothing is ignored yet",
        "ignored_saved": "Ignore list updated",
        "ignored_need_id": "Plugin id is required",
        "ignored_title": "Ignored plugins",
        "ignored_pick_title": "Choose plugin",
        "ignored_pick_hint": "Select an installed plugin:",
        "ignored_no_plugins": "No installed plugins found",
        "channels_pick_title": "Select channels",
        "channels_pick_hint": "Your public channels and groups. Tap to toggle.",
        "channels_pick_selected": "Selected: {}",
        "channels_pick_manual": "Enter manually",
        "channels_none_available": "No public channels found among your chats. Use manual input.",
        "channels_choose_method": "Choose how to configure channels:",
        "channels_open_tg_picker": "Open TG picker",
        "channels_enter_username": "Enter @username",
        "channels_no_username_selected": "Selected chats have no public @username",
        "version_same_line": "{}  \u2192  {}",
        "channel_suffix": "@{}",
        "ignore_question": "Are you sure you want to ignore this update?",
        "ignore_all_versions": "Ignore all versions of this plugin",
        "ignore_this_version": "Ignore only this version",
        "ignored_bulletin": "Update ignored",
        "update_all": "Update all",
        "updating_all_title": "Updating plugins",
        "updating_progress": "Updating {}/{}: {}...",
        "preparing_update": "Preparing {}...",
        "update_all_done": "Updated {} plugin(s)",
        "update_all_partial": "Updated: {}, failed: {}",
        "update_download_failed": "Failed to download plugin file",
    },
    "ru": {
        "plugin_name": "Проверка обновлений плагинов",
        "check_button": "Проверить обновления",
        "auto_check": "Проверять при запуске",
        "auto_check_sub": "Тихо проверять при запуске приложения, уведомлять только если есть обновления",
        "scan_in_background": "Сканировать в фоне",
        "scan_in_background_sub": "Продолжать проверку при сворачивании клиента и показать результат при возвращении",
        "channels_header": "Каналы",
        "channels_hint": "Каналы через пробел",
        "channels_edit": "Изменить каналы",
        "save": "Сохранить",
        "channels_saved": "Каналы сохранены",
        "minimize": "Свернуть",
        "minimized_info": "Проверка продолжится в фоне",
        "show_badge": "Уведомление на главном экране",
        "show_badge_sub": "Показывать баннер сверху списка чатов, когда есть обновления плагинов",
        "updates_bulletin_msg": "Доступно {}",
        "updates_bulletin_btn": "Открыть",
        "banner_title": "Доступны обновления плагинов",
        "banner_tap_hint": "Нажмите для подробностей",
        "history_header": "История",
        "open_results": "Открыть результаты последней проверки",
        "no_scan": "Проверок ещё не было",
        "updates_available": "Доступно обновлений: {}",
        "all_up_to_date": "Все плагины актуальны",
        "no_plugins": "Установленных плагинов не найдено.",
        "no_channels": "Каналы не настроены.",
"checking_title": "Проверка обновлений",
        "waiting_connection": "Ожидание соединения...",
        "reading_plugins": "Чтение установленных плагинов...",
        "found_plugins": "Найдено {} плагинов. Проверка {} каналов...",
        "resolving_channel": "Разрешение @{}... ({}/{})",
"searching_channel": "Поиск файлов в @{}...",
        "searching_page": "Поиск в @{}... (страница {})",
        "deep_scan_phase": "Сканирование истории для ненайденных плагинов...",
        "deep_scan_channel": "Глубокое сканирование @{}... ({}/{})",
        "deep_scan_page": "Глубокий поиск в @{}... (страница {})",
        "downloading_files": "Загрузка {} файлов...",
        "downloading_progress": "Загружено {}/{} файлов...",
        "comparing_versions": "Сравнение версий...",
        "done": "Готово!",
        "error_comparing": "Ошибка при сравнении версий",
        "results_title": "Результаты проверки",
        "updates_header": "\U0001f504 Доступны обновления ({}):",
        "update_line": "  \u2022 {}",
        "version_line": "    {} \u2192 {}  (@{})",
        "up_to_date_header": "\u2705 Актуальны: {} плагинов",
        "not_found_header": "\u2753 Не найдены в каналах ({}):",
        "not_found_item": "  \u2022 {}",
        "channel_errors_header": "\u26a0\ufe0f Ошибки каналов:",
        "channel_error_item": "  \u26a0\ufe0f @{}: {}",
        "open_in_channel": "Открыть в канале",
        "close": "Закрыть",
        "ok": "ОК",
        "back": "Назад",
        "open_plugin_in_channel": "Открыть плагин в канале",
        "failed_open": "Не удалось открыть сообщение",
        "check_complete": "Проверка завершена",
        "no_plugins_to_check": "Нет плагинов для проверки.",
        "cancel": "Отмена",
        "check_cancelled": "Проверка отменена",
        "tab_updates": "Обновления",
        "tab_not_found": "Не найдены",
        "tab_up_to_date": "Актуальные",
        "not_found_hint": "Не найден в каналах",
        "tab_updates_desc": "Для этих плагинов доступны обновления:",
        "tab_updates_empty": "Доступных обновлений нет",
        "tab_not_found_desc": "Эти плагины не найдены в подключённых каналах. Если знаете канал, где есть такой плагин — добавьте его в настройки проверки (только если доверяете источнику).",
        "tab_not_found_empty": "Все плагины найдены в подключённых каналах",
        "tab_up_to_date_desc": "Эти плагины уже на актуальной версии:",
        "tab_up_to_date_empty": "Все плагины актуальны",
        "ignored_header": "Игнорируемые обновления",
        "ignored_manage": "Управление игнорируемыми",
        "ignored_none": "Нет игнорируемых плагинов",
        "ignored_summary": "Игнорируется плагинов: {}",
        "ignored_add": "Добавить игнорирование",
        "ignored_hint_id": "ID плагина",
        "ignored_hint_version": "Версия (пусто = все версии)",
        "ignored_all_label": "все версии",
        "ignored_versions_label": "версии: {}",
        "ignored_empty_list": "Список пуст",
        "ignored_saved": "Список игнорирования обновлён",
        "ignored_need_id": "Укажите ID плагина",
        "ignored_title": "Игнорируемые плагины",
        "ignored_pick_title": "Выберите плагин",
        "ignored_pick_hint": "Выберите установленный плагин:",
        "ignored_no_plugins": "Установленные плагины не найдены",
        "channels_pick_title": "Выбор каналов",
        "channels_pick_hint": "Ваши публичные каналы и группы. Нажмите, чтобы выбрать.",
        "channels_pick_selected": "Выбрано: {}",
        "channels_pick_manual": "Ввести вручную",
        "channels_none_available": "Среди ваших чатов нет публичных каналов. Используйте ручной ввод.",
        "channels_choose_method": "Выберите способ настройки каналов:",
        "channels_open_tg_picker": "Открыть TG пикер",
        "channels_enter_username": "Указать @username",
        "channels_no_username_selected": "У выбранных чатов нет публичного @username",
        "version_same_line": "{}  \u2192  {}",
        "channel_suffix": "@{}",
        "ignore_question": "Уверены, что хотите игнорировать данное обновление?",
        "ignore_all_versions": "Игнорировать все версии данного плагина",
        "ignore_this_version": "Игнорировать только эту версию",
        "ignored_bulletin": "Обновление игнорируется",
        "update_all": "Обновить все",
        "updating_all_title": "Обновление плагинов",
        "updating_progress": "Обновление {}/{}: {}...",
        "preparing_update": "Подготовка {}...",
        "update_all_done": "Обновлено плагинов: {}",
        "update_all_partial": "Обновлено: {}, ошибок: {}",
        "update_download_failed": "Не удалось загрузить файл плагина",
    }
}

DEFAULT_CHANNELS_TEXT = (
    "@exteraPluginsSup @MaxExteraPlugins @swagnonher @RnPlugins "
    "@QuantaPlugins @meeownnews @ytilities @CactusPlugins "
    "@anivPlugins @zwyPlugins @shikaatuxplugins @bleizixPlugins "
    "@PESSDES_Plugins @TheDotted"
)

CACHE_FILE_NAME = "plugin_update_checker_cache.json"
CACHE_VERSION = 2

HISTORY_PAGE_LIMIT = 100
MAX_HISTORY_PAGES = 200
MAX_DEEP_SCAN_PAGES = 200

MAX_CONCURRENT_CHANNELS = 3
POLL_INTERVAL_MS = 180
FILES_PER_POLL = 16
MAX_CONCURRENT_DOWNLOADS = 6
MAX_DOWNLOAD_ATTEMPTS = 100
RELOAD_EVERY_ATTEMPTS = 20
MAX_TIER2_DOWNLOADS = 120

CONNECTION_POLL_MS = 2000
CONNECTION_WAIT_TIMEOUT_S = 45.0

PROGRESS_THROTTLE_MS = 330.0

PROGRESS_SEARCH_BASE = 5
PROGRESS_SEARCH_SPAN = 28
PROGRESS_DL1_BASE = 35
PROGRESS_DL1_SPAN = 30
PROGRESS_DEEP_INTRO = 66
PROGRESS_DEEP_BASE = 67
PROGRESS_DEEP_SPAN = 18
PROGRESS_DL2_BASE = 85
PROGRESS_DL2_SPAN = 12
PROGRESS_FINALIZE = 98

AUTO_CHECK_DELAY_MS = 15000
AUTO_CHECK_MIN_INTERVAL_S = 30 * 60.0
DEEP_SCAN_MIN_INTERVAL_S = 3 * 24 * 3600.0
FULL_SCAN_MIN_INTERVAL_S = 3 * 24 * 3600.0
INCREMENTAL_SLACK_S = 24 * 3600

ONLINE_CONNECTION_STATES = (3, 5)


if dynamic_proxy is not None and NotificationCenter is not None:

    class _ConnectionStateDelegate(dynamic_proxy(NotificationCenter.NotificationCenterDelegate)):

        def __init__(self, plugin):
            self._plugin = plugin

        def didReceivedNotification(self, nid, account, args):
            try:
                plugin = self._plugin
                if plugin is not None:
                    plugin._on_connection_state()
            except Exception:
                pass


    class _PluginsUpdatedDelegate(dynamic_proxy(NotificationCenter.NotificationCenterDelegate)):

        def __init__(self, plugin):
            self._plugin = plugin

        def didReceivedNotification(self, nid, account, args):
            try:
                plugin = self._plugin
                if plugin is not None:
                    plugin._on_plugins_updated_notification()
            except Exception:
                pass

else:

    _ConnectionStateDelegate = None
    _PluginsUpdatedDelegate = None


def entry_name(file_path):
    try:
        return os.path.basename(str(file_path))
    except Exception:
        return str(file_path)


PUC_BUTTON_ID = 231
PULSE_MAX_ALPHA = 0x3C
PULSE_DURATION_MS = 1200


# ------------------------------------------------------------------
# Material Design 3 (M3 / Material You) Semantic Color Tokens & Helpers
# Supports Android 12+ Dynamic Color with tonal M3 Light/Dark fallback
# Pure-Python bit-shifting only (NEVER call Java Color.red/green/blue/rgb)
# ------------------------------------------------------------------

def _m3_i32(val):
    v = int(val) & 0xFFFFFFFF
    return v - 0x100000000 if v >= 0x80000000 else v


def _m3_with_alpha(color_int, alpha_byte):
    return _m3_i32(((int(alpha_byte) & 0xFF) << 24) | (int(color_int) & 0x00FFFFFF))


def _m3_blend(c1, c2, ratio):
    c1 = int(c1) & 0xFFFFFFFF
    c2 = int(c2) & 0xFFFFFFFF
    inv = 1.0 - float(ratio)
    r1, g1, b1 = (c1 >> 16) & 0xFF, (c1 >> 8) & 0xFF, c1 & 0xFF
    r2, g2, b2 = (c2 >> 16) & 0xFF, (c2 >> 8) & 0xFF, c2 & 0xFF
    r = max(0, min(255, int(r1 * inv + r2 * ratio)))
    g = max(0, min(255, int(g1 * inv + g2 * ratio)))
    b = max(0, min(255, int(b1 * inv + b2 * ratio)))
    return _m3_i32(0xFF000000 | (r << 16) | (g << 8) | b)


def _m3_dp(val):
    try:
        if AndroidUtilities is not None:
            return int(AndroidUtilities.dp(float(val)))
    except Exception:
        pass
    return int(round(float(val) * 3.0))


def _m3_bold():
    try:
        if AndroidUtilities is not None:
            return AndroidUtilities.bold()
    except Exception:
        pass
    try:
        from android.graphics import Typeface
        return Typeface.DEFAULT_BOLD
    except Exception:
        return None


class _M3Palette:
    @staticmethod
    def _sys_color(ctx, name, fallback):
        try:
            if ctx is not None and jclass is not None:
                Build = jclass("android.os.Build")
                if int(Build.VERSION.SDK_INT) >= 31:
                    res_id = int(ctx.getResources().getIdentifier(name, "color", "android"))
                    if res_id != 0:
                        return _m3_i32(ctx.getColor(res_id))
        except Exception:
            pass
        return _m3_i32(fallback)

    @classmethod
    def resolve(cls, ctx=None):
        is_dark = False
        try:
            if Theme is not None:
                is_dark = bool(Theme.isCurrentThemeDark())
        except Exception:
            pass
        return cls(ctx, is_dark)

    def __init__(self, ctx, is_dark):
        self.dark = bool(is_dark)
        if self.dark:
            n900 = self._sys_color(ctx, "system_neutral1_900", 0xFF191C20)
            n800 = self._sys_color(ctx, "system_neutral1_800", 0xFF2E3135)
            n1000 = self._sys_color(ctx, "system_neutral1_1000", 0xFF0C0E12)
            n100 = self._sys_color(ctx, "system_neutral1_100", 0xFFE2E2E9)
            nv200 = self._sys_color(ctx, "system_neutral2_200", 0xFFC4C6D0)
            nv400 = self._sys_color(ctx, "system_neutral2_400", 0xFF8E9099)
            nv700 = self._sys_color(ctx, "system_neutral2_700", 0xFF44474F)

            self.surface = _m3_blend(n900, n1000, 0.55)
            self.surfaceContainerLow = _m3_blend(n900, n1000, 0.25)
            self.surfaceContainer = n900
            self.surfaceContainerHigh = _m3_blend(n900, n800, 0.45)
            self.surfaceContainerHighest = _m3_blend(n900, n800, 0.85)

            self.primary = self._sys_color(ctx, "system_accent1_200", 0xFFB0C6FF)
            self.onPrimary = self._sys_color(ctx, "system_accent1_800", 0xFF002D6E)
            self.primaryContainer = self._sys_color(ctx, "system_accent1_700", 0xFF28437F)
            self.onPrimaryContainer = self._sys_color(ctx, "system_accent1_100", 0xFFD9E2FF)

            self.secondaryContainer = self._sys_color(ctx, "system_accent2_700", 0xFF3E4759)
            self.onSecondaryContainer = self._sys_color(ctx, "system_accent2_100", 0xFFDAE2F9)

            self.onSurface = n100
            self.onSurfaceVariant = nv200
            self.outline = nv400
            self.outlineVariant = nv700

            self.okFg = _m3_i32(0xFF5EE0A0)
            self.okBg = _m3_i32(0x2834D399)
            self.warnFg = _m3_i32(0xFFFFB25E)
            self.warnBg = _m3_i32(0x2EFF9500)
            self.errorFg = _m3_i32(0xFFFF8982)
            self.errorBg = _m3_i32(0x33EF4444)
        else:
            n10 = self._sys_color(ctx, "system_neutral1_10", 0xFFFBFBFF)
            n50 = self._sys_color(ctx, "system_neutral1_50", 0xFFF0F1F8)
            n100 = self._sys_color(ctx, "system_neutral1_100", 0xFFE3E5EE)
            n900 = self._sys_color(ctx, "system_neutral1_900", 0xFF1A1B20)
            nv700 = self._sys_color(ctx, "system_neutral2_700", 0xFF45464F)
            nv500 = self._sys_color(ctx, "system_neutral2_500", 0xFF757780)
            nv200 = self._sys_color(ctx, "system_neutral2_200", 0xFFC5C6D0)

            self.surface = _m3_blend(n10, n50, 0.25)
            self.surfaceContainerLow = _m3_blend(n10, n50, 0.55)
            self.surfaceContainer = n50
            self.surfaceContainerHigh = _m3_blend(n50, n100, 0.50)
            self.surfaceContainerHighest = n100

            self.primary = self._sys_color(ctx, "system_accent1_600", 0xFF3E5AA9)
            self.onPrimary = _m3_i32(0xFFFFFFFF)
            self.primaryContainer = self._sys_color(ctx, "system_accent1_100", 0xFFD9E2FF)
            self.onPrimaryContainer = self._sys_color(ctx, "system_accent1_900", 0xFF001945)

            self.secondaryContainer = self._sys_color(ctx, "system_accent2_100", 0xFFDAE2F9)
            self.onSecondaryContainer = self._sys_color(ctx, "system_accent2_900", 0xFF131C2B)

            self.onSurface = n900
            self.onSurfaceVariant = nv700
            self.outline = nv500
            self.outlineVariant = nv200

            self.okFg = _m3_i32(0xFF147A4B)
            self.okBg = _m3_i32(0x1E10B981)
            self.warnFg = _m3_i32(0xFFC25E00)
            self.warnBg = _m3_i32(0x1FED6C02)
            self.errorFg = _m3_i32(0xFFB3261E)
            self.errorBg = _m3_i32(0x22DC2626)

        self.rippleOnSurface = _m3_with_alpha(self.onSurface, 0x1A)
        self.rippleOnPrimary = _m3_with_alpha(self.onPrimary, 0x26)
        self.rippleOnContainer = _m3_with_alpha(self.onPrimaryContainer, 0x1F)
        self.rippleOnError = _m3_with_alpha(self.errorFg, 0x26)


def _m3_shape(bg_color, top_dp, bot_dp=None, stroke_color=0):
    if bot_dp is None:
        bot_dp = top_dp
    gd_cls = GradientDrawable
    if gd_cls is None and jclass is not None:
        gd_cls = jclass("android.graphics.drawable.GradientDrawable")
    t_r = float(_m3_dp(top_dp))
    b_r = float(_m3_dp(bot_dp))
    gd = gd_cls()
    gd.setColor(_m3_i32(bg_color))
    gd.setCornerRadii([t_r, t_r, t_r, t_r, b_r, b_r, b_r, b_r])
    if stroke_color:
        gd.setStroke(_m3_dp(1), _m3_i32(stroke_color))
    return gd


def _m3_ripple(bg_color, ripple_color, top_dp, bot_dp=None, stroke_color=0):
    if bot_dp is None:
        bot_dp = top_dp
    try:
        RippleCls = None
        if find_class is not None:
            RippleCls = find_class("org.telegram.ui.Cells.BaseCell$RippleDrawableSafe")
        if RippleCls is None:
            try:
                RippleCls = jclass("org.telegram.ui.Cells.BaseCell$RippleDrawableSafe")
            except Exception:
                RippleCls = None
        if RippleCls is None:
            RippleCls = jclass("android.graphics.drawable.RippleDrawable")
        ColorStateList = jclass("android.content.res.ColorStateList")
        content = _m3_shape(bg_color, top_dp, bot_dp, stroke_color)
        mask = _m3_shape(0xFFFFFFFF, top_dp, bot_dp, 0)
        return RippleCls(ColorStateList.valueOf(_m3_i32(ripple_color)), content, mask)
    except Exception:
        return _m3_shape(bg_color, top_dp, bot_dp, stroke_color)


def _m3_haptic(view):
    try:
        if view is not None and jclass is not None:
            HFC = jclass("android.view.HapticFeedbackConstants")
            view.performHapticFeedback(HFC.KEYBOARD_TAP)
    except Exception:
        pass


def _m3_nav_bottom():
    try:
        if AndroidUtilities is not None:
            return int(AndroidUtilities.navigationBarHeight)
    except Exception:
        pass
    return 0


def _m3_style_input(edit_text, pal):
    try:
        edit_text.setTextColor(pal.onSurface)
        edit_text.setHintTextColor(pal.onSurfaceVariant)
        edit_text.setBackground(_m3_shape(pal.surfaceContainerHigh, 12, 12, pal.outlineVariant))
        edit_text.setPadding(_m3_dp(14), _m3_dp(12), _m3_dp(14), _m3_dp(12))
    except Exception:
        pass


def _m3_pill_button(ctx, text, bg_color, fg_color, ripple_color, on_click=None, stroke_color=0, pad_h=18, pad_v=11, text_size=14.0):
    from android.widget import TextView
    from android.view import Gravity
    btn = TextView(ctx)
    btn.setText(str(text))
    btn.setAllCaps(False)
    btn.setSingleLine(True)
    btn.setTextSize(float(text_size))
    btn.setTextColor(_m3_i32(fg_color))
    bold_tf = _m3_bold()
    if bold_tf is not None:
        btn.setTypeface(bold_tf)
    btn.setGravity(Gravity.CENTER)
    btn.setPadding(_m3_dp(pad_h), _m3_dp(pad_v), _m3_dp(pad_h), _m3_dp(pad_v))
    btn.setMinimumHeight(_m3_dp(40))
    btn.setBackground(_m3_ripple(bg_color, ripple_color, 999, 999, stroke_color))
    btn.setClickable(True)
    btn.setFocusable(True)
    if on_click is not None and OnClickListener is not None:
        def _handler(v):
            _m3_haptic(v)
            on_click(v)
        btn.setOnClickListener(OnClickListener(_handler))
    return btn


def _m3_create_sheet(activity, pal, focusable=False):
    from android.widget import LinearLayout
    from android.view import Gravity, View as AndroidView
    from org.telegram.ui.ActionBar import BottomSheet

    nav_bottom = _m3_nav_bottom()
    sheet = BottomSheet(activity, bool(focusable))
    try:
        sheet.setApplyBottomPadding(False)
    except Exception:
        pass
    try:
        sheet.setBackgroundColor(pal.surfaceContainerLow)
    except Exception:
        pass
    try:
        sheet.fixNavigationBar(pal.surfaceContainerLow)
    except Exception:
        pass

    root = LinearLayout(activity)
    root.setOrientation(LinearLayout.VERTICAL)
    root.setBackground(_m3_shape(pal.surfaceContainerLow, 28, 0, 0))
    try:
        root.setElevation(0.0)
    except Exception:
        pass
    root.setPadding(_m3_dp(20), _m3_dp(10), _m3_dp(20), _m3_dp(20) + nav_bottom)

    handle = AndroidView(activity)
    handle.setBackground(_m3_shape(_m3_with_alpha(pal.outline, 0x66), 999, 999, 0))
    h_lp = LinearLayout.LayoutParams(_m3_dp(36), _m3_dp(4))
    h_lp.gravity = Gravity.CENTER_HORIZONTAL
    h_lp.bottomMargin = _m3_dp(14)
    root.addView(handle, h_lp)
    return sheet, root


def _m3_create_dialog(activity, pal, cancelable=True):
    from android.app import Dialog
    from android.graphics.drawable import ColorDrawable
    from android.view import Window
    from android.widget import FrameLayout, LinearLayout

    dlg = Dialog(activity)
    try:
        dlg.requestWindowFeature(Window.FEATURE_NO_TITLE)
    except Exception:
        pass
    try:
        dlg.setCancelable(bool(cancelable))
        dlg.setCanceledOnTouchOutside(bool(cancelable))
    except Exception:
        pass

    outer = FrameLayout(activity)
    outer.setPadding(_m3_dp(20), _m3_dp(20), _m3_dp(20), _m3_dp(20))

    card = LinearLayout(activity)
    card.setOrientation(LinearLayout.VERTICAL)
    card.setBackground(_m3_shape(pal.surfaceContainerHigh, 28, 28, 0))
    try:
        card.setElevation(0.0)
    except Exception:
        pass
    card.setPadding(_m3_dp(24), _m3_dp(22), _m3_dp(24), _m3_dp(20))

    outer.addView(card, FrameLayout.LayoutParams(-1, -2))
    dlg.setContentView(outer)
    try:
        win = dlg.getWindow()
        if win is not None:
            win.setBackgroundDrawable(ColorDrawable(0))
            win.setLayout(-1, -2)
    except Exception:
        pass
    return dlg, card


if dynamic_proxy is not None and ValueAnimator is not None:

    class _PulseUpdateListener(dynamic_proxy(ValueAnimator.AnimatorUpdateListener)):

        def __init__(self, plugin, item, drawable):
            super().__init__()
            self._plugin = plugin
            self._item = item
            self._drawable = drawable

        def onAnimationUpdate(self, animator):
            try:
                v = float(animator.getAnimatedValue())
                alpha = int(PULSE_MAX_ALPHA * v)
                color = (alpha << 24) | 0x00FF3B30
                if self._drawable is not None:
                    self._drawable.setColor(color)
                else:
                    self._item.setBackgroundColor(color)
            except Exception:
                pass

else:

    _PulseUpdateListener = None


class _DialogsCreateViewHook:
    def __init__(self, plugin):
        self.plugin = plugin

    def after_hooked_method(self, param):
        try:
            fragment = param.thisObject
            if not self.plugin._is_main_dialogs_screen(fragment):
                return
            self.plugin._injected_btn = None
            run_on_ui_thread(lambda: self.plugin._add_icon_to_fragment(fragment), 300)
            if self.plugin._updates:
                run_on_queue(self.plugin._reconcile_stored_updates, WORK_QUEUE, 350)
        except Exception:
            pass


class _DialogsResumeHook:
    def __init__(self, plugin):
        self.plugin = plugin

    def after_hooked_method(self, param):
        try:
            fragment = param.thisObject
            if not self.plugin._is_main_dialogs_screen(fragment):
                return
            self.plugin._add_icon_to_fragment(fragment)
            if self.plugin._updates:
                run_on_queue(self.plugin._reconcile_stored_updates, WORK_QUEUE, 100)
        except Exception:
            pass


class _DialogsVisibleHook:
    def __init__(self, plugin):
        self.plugin = plugin

    def after_hooked_method(self, param):
        try:
            fragment = param.thisObject
            if not self.plugin._is_main_dialogs_screen(fragment):
                return
            run_on_ui_thread(lambda: self.plugin._add_icon_to_fragment(fragment), 200)
            if self.plugin._updates:
                run_on_queue(self.plugin._reconcile_stored_updates, WORK_QUEUE, 250)
        except Exception:
            pass



# ============================================================
# MaxExteraPlugins Shared Author & Channel Subscription Module
# ============================================================
class AuthorChannelHelper:
    GLOBAL_PREFS_NAME = "max_extera_plugins_global"
    HINT_TAG = "mep_sub_hint_cell"

    DEFAULT_LINKS = {
        "channel_username": "MaxExteraPlugins",
        "channel_url": "https://t.me/MaxExteraPlugins",
        "header": {"ru": "MaxExteraPlugins", "en": "MaxExteraPlugins"},
        "buttons": [
            {"title": {"ru": "Канал автора", "en": "Author's Channel"}, "icon": "msg_channel", "url": "https://t.me/MaxExteraPlugins"},
            {"title": {"ru": "Сообщить о баге", "en": "Report a bug"}, "icon": "msg_help", "url": "https://t.me/MaxExteraBot"},
            {"title": {"ru": "Исходный код", "en": "Source code"}, "icon": "msg_link", "url": "https://github.com/MaxExteraPlugins/plugin_update_checker"}
        ]
    }

    _TEXTS = {
        "hint_title": {"ru": "MaxExteraPlugins", "en": "MaxExteraPlugins"},
        "hint_subtitle": {
            "ru": "Вы используете наши плагины — будем рады подписке!",
            "en": "You use our plugins — we'd appreciate your subscription!"
        },
        "settings_channel": {"ru": "Канал автора", "en": "Author's Channel"},
        "settings_bug_report": {"ru": "Сообщить о баге", "en": "Report a bug"}
    }

    @classmethod
    def is_ru(cls) -> bool:
        try:
            from org.telegram.messenger import LocaleController
            lang = str(LocaleController.getInstance().getCurrentLocale().getLanguage() or "").lower()
            return lang in ("ru", "be", "uk", "kk")
        except Exception:
            return False

    @classmethod
    def tr(cls, key: str) -> str:
        entry = cls._TEXTS.get(key, {})
        return entry.get("ru" if cls.is_ru() else "en", entry.get("en", key))

    def __init__(self, plugin, icon_sticker=None):
        self.plugin = plugin
        self.icon_sticker = icon_sticker or getattr(plugin, "__icon__", "MaxExteraPluginsStickers/1")
        self._stopped = False
        self._not_sub_verified = False
        self._recheck_on_resume = False
        self._dialogs_hooks = []

    def _get_global_prefs(self):
        try:
            from org.telegram.messenger import ApplicationLoader
            ctx = ApplicationLoader.applicationContext
            if ctx is not None:
                return ctx.getSharedPreferences(self.GLOBAL_PREFS_NAME, 0)
        except Exception:
            pass
        return None

    def _get_g_bool(self, key: str, default: bool = False) -> bool:
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                return bool(prefs.getBoolean(key, default))
        except Exception:
            pass
        return default

    def _set_g_bool(self, key: str, val: bool):
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                prefs.edit().putBoolean(key, bool(val)).apply()
        except Exception:
            pass

    def _get_g_long(self, key: str, default: int = 0) -> int:
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                return int(prefs.getLong(key, int(default)))
        except Exception:
            pass
        return int(default)

    def _set_g_long(self, key: str, val: int):
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                prefs.edit().putLong(key, int(val)).apply()
        except Exception:
            pass

    def _get_g_str(self, key: str, default=None):
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                return prefs.getString(key, default)
        except Exception:
            pass
        return default

    def _set_g_str(self, key: str, val: str):
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                prefs.edit().putString(key, str(val)).apply()
        except Exception:
            pass

    def _is_globally_dismissed(self) -> bool:
        if self._get_g_bool("sub_card_dismissed", False):
            return True
        try:
            if bool(self.plugin.get_setting("never_show_sub_prompt", False)):
                self._set_g_bool("sub_card_dismissed", True)
                return True
        except Exception:
            pass
        return False

    def _is_globally_subscribed(self) -> bool:
        if self._get_g_bool("sub_was_subscribed", False):
            return True
        try:
            if bool(self.plugin.get_setting("was_subscribed", False)):
                self._set_g_bool("sub_was_subscribed", True)
                return True
        except Exception:
            pass
        return False

    def on_load(self):
        self._stopped = False
        self._not_sub_verified = False
        self._recheck_on_resume = False
        if not self._is_globally_dismissed() and not self._is_globally_subscribed():
            self._ensure_channel_resolved_async()
            self._install_dialogs_hooks()
            self._check_initial_subscription_flow()

    def on_event(self, event_type):
        try:
            if self._stopped or not self._recheck_on_resume:
                return
            if self._is_globally_dismissed() or self._is_globally_subscribed():
                self._recheck_on_resume = False
                self._hide_hint_now()
                return
            name = str(event_type).upper()
            if name.endswith("START") or name.endswith("RESUME"):
                self._recheck_on_resume = False
                def _bg_check():
                    try:
                        if self._stopped:
                            return
                        if self.is_subscribed():
                            self._set_g_bool("sub_was_subscribed", True)
                            try:
                                self.plugin.set_setting("was_subscribed", True)
                            except Exception:
                                pass
                            self._not_sub_verified = False
                            self._hide_hint_now()
                    except Exception:
                        pass
                from client_utils import run_on_queue, EXTERNAL_NETWORK_QUEUE
                run_on_queue(_bg_check, EXTERNAL_NETWORK_QUEUE)
        except Exception:
            pass

    def on_unload(self):
        self._stopped = True
        self._unhook_dialogs()

    def is_allowed(self) -> bool:
        return True

    def _get_links(self) -> dict:
        return self.DEFAULT_LINKS

    def _ensure_channel_resolved_async(self):
        def worker():
            try:
                if self._stopped:
                    return
                cid = self._get_g_long("resolved_channel_id", 0) or int(self.plugin.get_setting("resolved_channel_id", 0) or 0)
                if not cid:
                    links = self._get_links()
                    self._resolve_channel_in_telegram(links.get("channel_username", "MaxExteraPlugins"))
            except Exception:
                pass
        from client_utils import run_on_queue, EXTERNAL_NETWORK_QUEUE
        run_on_queue(worker, EXTERNAL_NETWORK_QUEUE)

    def _open_url(self, url: str, view=None):
        try:
            from org.telegram.messenger.browser import Browser
            from org.telegram.messenger import ApplicationLoader
            from client_utils import get_last_fragment
            ctx = None
            if view is not None:
                ctx = view.getContext()
            if ctx is None:
                frag = get_last_fragment()
                if frag is not None:
                    ctx = frag.getParentActivity()
            if ctx is None:
                ctx = ApplicationLoader.applicationContext
            Browser.openUrl(ctx, url)
        except Exception:
            pass

    def _resolve_channel_in_telegram(self, username: str):
        try:
            from org.telegram.messenger import UserConfig, MessagesController
            from org.telegram.tgnet import ConnectionsManager
            from client_utils import RequestCallback
            from java import jclass as _jclass
            clean_user = str(username or "").lstrip("@")
            if not clean_user:
                return
            acc = int(UserConfig.selectedAccount)
            mc = MessagesController.getInstance(acc)
            if not mc:
                return
            req = None
            for _cls_name in ("org.telegram.tlgen.TLMethod_contacts_resolveUsername", "org.telegram.tgnet.TLRPC$TL_contacts_resolveUsername"):
                try:
                    _c = _jclass(_cls_name)
                    if _c is not None:
                        req = _c()
                        break
                except Exception:
                    pass
            if req is None:
                return
            req.username = clean_user
            helper_ref = self
            def _on_resolved(response, error):
                try:
                    if helper_ref._stopped or error is not None or response is None:
                        return
                    chats = getattr(response, "chats", None)
                    if chats is not None and chats.size() > 0:
                        try:
                            MessagesController.getInstance(acc).putChats(chats, False)
                        except Exception:
                            pass
                        c = chats.get(0)
                        cid = int(getattr(c, "id", 0) or 0)
                        if cid > 0:
                            helper_ref._set_g_long("resolved_channel_id", cid)
                            try:
                                helper_ref.plugin.set_setting("resolved_channel_id", cid)
                            except Exception:
                                pass
                except Exception:
                    pass
            ConnectionsManager.getInstance(acc).sendRequest(req, RequestCallback(_on_resolved, acc))
        except Exception:
            pass

    def is_subscribed(self) -> bool:
        try:
            from org.telegram.messenger import UserConfig, MessagesController, MessagesStorage
            from java.lang import Long as JLong
            links = self._get_links()
            target = str(links.get("channel_username", "MaxExteraPlugins") or "MaxExteraPlugins").lower().lstrip("@")
            saved_cid = self._get_g_long("resolved_channel_id", 0) or int(self.plugin.get_setting("resolved_channel_id", 0) or 0)

            for acc in range(UserConfig.MAX_ACCOUNT_COUNT):
                try:
                    uconf = UserConfig.getInstance(acc)
                    if not uconf.isClientActivated():
                        continue

                    mc = MessagesController.getInstance(acc)
                    storage = MessagesStorage.getInstance(acc)

                    # 1. In-memory check by resolved_channel_id
                    if saved_cid and mc is not None:
                        try:
                            c = mc.getChat(JLong(saved_cid))
                            if c is not None:
                                left = bool(getattr(c, "left", True))
                                kicked = bool(getattr(c, "kicked", False))
                                if not left and not kicked:
                                    return True
                        except Exception:
                            pass

                    # 2. In-memory check by username
                    if mc is not None:
                        try:
                            chat = mc.getUserOrChat(target)
                            if chat is not None:
                                cid = int(getattr(chat, "id", 0) or 0)
                                if cid and not saved_cid:
                                    saved_cid = cid
                                    self._set_g_long("resolved_channel_id", cid)
                                    try:
                                        self.plugin.set_setting("resolved_channel_id", cid)
                                    except Exception:
                                        pass
                                left = bool(getattr(chat, "left", True))
                                kicked = bool(getattr(chat, "kicked", False))
                                if not left and not kicked:
                                    return True
                        except Exception:
                            pass

                    # 3. In-memory dialogs check
                    if mc is not None:
                        try:
                            dialog_lists = []
                            d_chan = getattr(mc, "dialogsChannelsOnly", None)
                            if d_chan is not None and d_chan.size() > 0:
                                dialog_lists.append(d_chan)
                            d_all = mc.getAllDialogs() if hasattr(mc, "getAllDialogs") else getattr(mc, "allDialogs", None)
                            if d_all is not None and d_all.size() > 0:
                                dialog_lists.append(d_all)

                            for d_list in dialog_lists:
                                limit = min(d_list.size(), 300)
                                for i in range(limit):
                                    d = d_list.get(i)
                                    did = getattr(d, "id", 0)
                                    if did < 0:
                                        cid = -did
                                        if saved_cid and cid == saved_cid:
                                            c = mc.getChat(JLong(cid))
                                            if c is not None:
                                                left = bool(getattr(c, "left", True))
                                                kicked = bool(getattr(c, "kicked", False))
                                                if not left and not kicked:
                                                    return True
                                        else:
                                            c = mc.getChat(JLong(cid))
                                            if c is not None:
                                                uname = str(getattr(c, "username", "") or "").lower()
                                                if uname == target:
                                                    if not saved_cid:
                                                        saved_cid = cid
                                                        self._set_g_long("resolved_channel_id", cid)
                                                        try:
                                                            self.plugin.set_setting("resolved_channel_id", cid)
                                                        except Exception:
                                                            pass
                                                    left = bool(getattr(c, "left", True))
                                                    kicked = bool(getattr(c, "kicked", False))
                                                    if not left and not kicked:
                                                        return True
                        except Exception:
                            pass

                    # 4. Storage check (SQLite on disk)
                    if storage is not None and saved_cid:
                        try:
                            if storage.containsLocalDialog(JLong(-saved_cid)):
                                c_sync = storage.getChatSync(JLong(saved_cid))
                                if c_sync is not None:
                                    left = bool(getattr(c_sync, "left", True))
                                    kicked = bool(getattr(c_sync, "kicked", False))
                                    if not left and not kicked:
                                        return True
                                else:
                                    return True
                        except Exception:
                            pass

                        try:
                            db = storage.getDatabase()
                            if db is not None:
                                cur = db.queryFinalized("SELECT did FROM dialogs WHERE did = ?", [JLong(-saved_cid)])
                                if cur is not None:
                                    has_row = bool(cur.next())
                                    cur.dispose()
                                    if has_row:
                                        return True
                        except Exception:
                            pass
                except Exception:
                    pass
        except Exception:
            pass
        return False

    def _build_author_items(self):
        from ui.settings import Header, Text
        links = self._get_links()
        buttons_config = links.get("buttons")

        author_items = []
        if isinstance(buttons_config, list):
            for btn in buttons_config:
                if not isinstance(btn, dict):
                    continue
                raw_url = btn.get("url")
                if isinstance(raw_url, dict):
                    keys = [
                        getattr(self.plugin, "id", None),
                        globals().get("__id__", None),
                        globals().get("__name__", None),
                        self.plugin.__class__.__name__
                    ]
                    keys += [k.lower() for k in keys if isinstance(k, str)]
                    resolved_url = ""
                    for k in keys:
                        if k and k in raw_url:
                            resolved_url = str(raw_url[k] or "").strip()
                            if resolved_url:
                                break
                    url = resolved_url
                elif isinstance(raw_url, str):
                    url = raw_url.strip()
                else:
                    url = ""

                if not url:
                    continue

                title_data = btn.get("title")
                if isinstance(title_data, dict):
                    title = title_data.get("ru" if self.is_ru() else "en") or title_data.get("en") or title_data.get("ru") or ""
                elif isinstance(title_data, str) and title_data:
                    title = title_data
                else:
                    title = btn.get("title_ru" if self.is_ru() else "title_en") or btn.get("title_ru") or btn.get("title_en") or ""

                if not title:
                    continue
                icon = str(btn.get("icon") or "msg_channel").strip()

                def make_click(u):
                    return lambda v=None: self._open_url(u, v)

                author_items.append(Text(text=title, icon=icon, on_click=make_click(url)))
        else:
            for k, text_key, icon_name in [
                ("channel_url", "settings_channel", "msg_channel"),
                ("bug_report_url", "settings_bug_report", "msg_help")
            ]:
                u = str(links.get(k) or "").strip()
                if u:
                    author_items.append(Text(text=self.tr(text_key), icon=icon_name, on_click=lambda v=None, target_u=u: self._open_url(target_u, v)))

        hdr = links.get("header") or "MaxExteraPlugins"
        if isinstance(hdr, dict):
            hdr_text = hdr.get("ru" if self.is_ru() else "en") or hdr.get("ru") or hdr.get("en") or "MaxExteraPlugins"
        else:
            hdr_text = str(hdr)
        return hdr_text, author_items

    def append_settings(self, original_items=None) -> list:
        from ui.settings import Header, Divider

        if original_items and any(getattr(x, "text", "") == "MaxExteraPlugins" for x in original_items if type(x).__name__ == "Header"):
            return original_items

        hdr_text, author_items = self._build_author_items()
        res = list(original_items) if original_items else []
        if author_items:
            if res and type(res[-1]).__name__ != "Divider":
                res.append(Divider())
            res.append(Header(text=hdr_text))
            res.extend(author_items)
        return res

    def prepend_settings(self, original_items=None) -> list:
        return self.append_settings(original_items)

    def _is_main_dialogs_screen(self, fragment) -> bool:
        try:
            if fragment is None:
                return False
            if str(fragment.getClass().getName()) != "org.telegram.ui.DialogsActivity":
                return False
            from hook_utils import get_private_field
            try:
                fid = get_private_field(fragment, "folderId")
                if fid is not None and int(fid) != 0:
                    return False
            except Exception:
                pass
            try:
                only_sel = get_private_field(fragment, "onlySelect")
                if bool(only_sel):
                    return False
            except Exception:
                pass
            return True
        except Exception:
            return False

    def _get_current_dialogs_fragment(self):
        try:
            from java import jclass
            LaunchActivity = jclass("org.telegram.ui.LaunchActivity")
            if hasattr(LaunchActivity, "getLastFragmentIncludeMainTabs"):
                f = LaunchActivity.getLastFragmentIncludeMainTabs()
                if f is not None and self._is_main_dialogs_screen(f):
                    return f
        except Exception:
            pass
        try:
            from client_utils import get_last_fragment
            f = get_last_fragment()
            if f is not None and self._is_main_dialogs_screen(f):
                return f
        except Exception:
            pass
        return None

    def _install_dialogs_hooks(self):
        if self._dialogs_hooks:
            return
        try:
            from hook_utils import find_class
            from base_plugin import MethodHook
            hook_all = getattr(self.plugin, "hook_all_methods", None)
            if hook_all is None:
                return
            dialogs_clazz = find_class("org.telegram.ui.DialogsActivity")
            if dialogs_clazz is None:
                return
            helper_ref = self

            class _MepDialogsHook(MethodHook):
                def after_hooked_method(self, param):
                    try:
                        if helper_ref._stopped or not helper_ref._not_sub_verified:
                            return
                        if helper_ref._is_globally_dismissed() or helper_ref._is_globally_subscribed():
                            helper_ref._hide_hint_on_fragment(param.thisObject)
                            return
                        helper_ref._show_hint_on_fragment(param.thisObject)
                    except Exception:
                        pass

            h_cls = _MepDialogsHook()
            for mname in ("onResume", "onBecomeFullyVisible"):
                try:
                    uh = hook_all(dialogs_clazz, mname, h_cls)
                    if uh is not None:
                        if isinstance(uh, (list, tuple, set)):
                            self._dialogs_hooks.extend([h for h in uh if h is not None])
                        else:
                            self._dialogs_hooks.append(uh)
                except Exception:
                    pass
        except Exception:
            pass

    def _unhook_dialogs(self):
        unhook = getattr(self.plugin, "unhook_method", None)
        if unhook is not None:
            for h in self._dialogs_hooks:
                try:
                    unhook(h)
                except Exception:
                    pass
        self._dialogs_hooks = []

    def _dismiss_hint_forever(self, top_panel, cell):
        self._set_g_bool("sub_card_dismissed", True)
        self._not_sub_verified = False
        self._recheck_on_resume = False
        self._unhook_dialogs()
        try:
            from android.view import View
            if top_panel is not None and cell is not None:
                if hasattr(top_panel, "setViewVisible"):
                    top_panel.setViewVisible(cell, False)
                else:
                    cell.setVisibility(View.GONE)
        except Exception:
            pass

    def _hide_hint_on_fragment(self, fragment):
        try:
            if fragment is None:
                return
            from hook_utils import get_private_field
            from android.view import View
            top_panel = get_private_field(fragment, "topPanelLayout")
            if top_panel is None:
                return
            cell = top_panel.findViewWithTag(self.HINT_TAG)
            if cell is not None:
                if hasattr(top_panel, "setViewVisible"):
                    top_panel.setViewVisible(cell, False)
                else:
                    cell.setVisibility(View.GONE)
        except Exception:
            pass

    def _hide_hint_now(self):
        def _ui():
            try:
                self._hide_hint_on_fragment(self._get_current_dialogs_fragment())
            except Exception:
                pass
        try:
            from android_utils import run_on_ui_thread
            run_on_ui_thread(_ui)
        except Exception:
            pass

    def _show_hint_on_fragment(self, fragment):
        try:
            if self._stopped or not self._is_main_dialogs_screen(fragment):
                return
            if self._is_globally_dismissed() or self._is_globally_subscribed():
                self._hide_hint_on_fragment(fragment)
                return
            from hook_utils import get_private_field
            from android.view import View
            top_panel = get_private_field(fragment, "topPanelLayout")
            if top_panel is None:
                return

            cell = None
            try:
                cell = top_panel.findViewWithTag(self.HINT_TAG)
            except Exception:
                cell = None

            if cell is not None:
                try:
                    if cell.getVisibility() == View.VISIBLE:
                        return
                except Exception:
                    pass

            if cell is None:
                from hook_utils import find_class
                from android_utils import OnClickListener
                hint_cls = find_class("org.telegram.ui.Cells.DialogsHintCell")
                if hint_cls is None:
                    return
                ctx = top_panel.getContext()
                if ctx is None:
                    return
                cell = hint_cls(ctx)
                try:
                    cell.setTag(self.HINT_TAG)
                except Exception:
                    pass
                try:
                    from org.telegram.ui.ActionBar import Theme
                    cell.setBackground(Theme.getSelectorDrawable(False))
                except Exception:
                    pass
                top_panel.addView(cell)

            title = self.tr("hint_title")
            sub = self.tr("hint_subtitle")
            try:
                cell.setText(title, sub, False, False)
            except Exception:
                try:
                    cell.setText(title, sub)
                except Exception:
                    pass

            from android_utils import OnClickListener
            links = self._get_links()
            url = str(links.get("channel_url") or "https://t.me/MaxExteraPlugins")

            def _on_click(v):
                self._recheck_on_resume = True
                self._open_url(url, v)

            def _on_close(v):
                self._dismiss_hint_forever(top_panel, cell)

            cell.setOnClickListener(OnClickListener(_on_click))
            try:
                cell.setOnCloseListener(OnClickListener(_on_close))
            except Exception:
                pass
            try:
                cell.updateColors()
            except Exception:
                pass
            try:
                if hasattr(top_panel, "setViewVisible"):
                    top_panel.setViewVisible(cell, True)
                else:
                    cell.setVisibility(View.VISIBLE)
            except Exception:
                pass
        except Exception:
            pass

    def _check_initial_subscription_flow(self):
        def flow():
            try:
                if self._stopped or self._is_globally_dismissed() or self._is_globally_subscribed():
                    return
                if self.is_subscribed():
                    self._set_g_bool("sub_was_subscribed", True)
                    try:
                        self.plugin.set_setting("was_subscribed", True)
                    except Exception:
                        pass
                    self._unhook_dialogs()
                    return
                if self._stopped or self._is_globally_dismissed():
                    return
                self._not_sub_verified = True
                def _ui():
                    try:
                        if self._stopped or self._is_globally_dismissed() or self._is_globally_subscribed():
                            return
                        frag = self._get_current_dialogs_fragment()
                        if frag is not None:
                            self._show_hint_on_fragment(frag)
                    except Exception:
                        pass
                from android_utils import run_on_ui_thread
                run_on_ui_thread(_ui)
            except Exception:
                pass
        from client_utils import run_on_queue, EXTERNAL_NETWORK_QUEUE
        run_on_queue(flow, EXTERNAL_NETWORK_QUEUE, 1500)



class PluginUpdateCheckerPlugin(BasePlugin):

    def on_app_event(self, event_type):
        if hasattr(self, "_author_helper"):
            self._author_helper.on_event(event_type)
        try:
            ev_name = str(event_type).upper()
            if "PAUSE" in ev_name or "STOP" in ev_name:
                self._app_in_background = True
                if getattr(self, "_checking", False) and not bool(self.get_setting("scan_in_background", True)):
                    self._end_check()
                    run_on_ui_thread(self._dismiss_loading_dialog)
            elif "RESUME" in ev_name or "START" in ev_name:
                self._app_in_background = False
                if getattr(self, "_pending_results_on_resume", False):
                    pending_silent = bool(getattr(self, "_pending_results_silent", False))
                    self._pending_results_on_resume = False
                    self._pending_results_silent = False
                    def _show_deferred():
                        try:
                            self._dismiss_loading_dialog()
                            if not pending_silent:
                                self._show_results_dialog()
                            if self._updates:
                                self._show_updates_bulletin()
                        except Exception as ex:
                            log(f"Error showing deferred results: {ex}")
                    run_on_ui_thread(_show_deferred, 250)
                elif getattr(self, "_updates", None):
                    run_on_queue(self._reconcile_stored_updates, WORK_QUEUE, 300)
        except Exception:
            pass

    def on_plugin_load(self):
        self._author_helper = AuthorChannelHelper(self, icon_sticker=globals().get("__icon__", "MaxExteraPluginsStickers/1"))
        self._author_helper.on_load()
        self._checking = False
        self._silent_mode = False
        self._app_in_background = False
        self._pending_results_on_resume = False
        self._pending_results_silent = False
        self._channel_queue = deque()
        self._active_channel_states = {}
        self._completed_channels_count = 0
        self._lock = threading.Lock()
        self._loading_dialog = None
        self._progress = 0
        self._progress_ts = 0
        self._total_files_to_download = 0
        self._files_downloaded = 0
        self._download_failures = 0
        self._updates = []
        self._up_to_date = []
        self._not_found = []
        self._last_scan_exists = False
        self._session = 0
        self._session_at_start = 0
        self._request_token = 0
        self._current_offset_id = 0
        self._auto_check_pending = False
        self._wait_pending = False
        self._conn_delegate = None
        self._conn_nc = None
        self._cache_data = {"channels": {}}
        self._new_cache_entries = {}
        self._download_priority = FileLoader.PRIORITY_HIGH
        self._incremental_since = 0
        self._channel_statuses = {}
        self._local_plugins = {}
        self._all_channel_files = []
        self._pending_downloads = deque()
        self._in_flight = {}
        self._poll_scheduled = False
        self._finalize_triggered = False
        self._download_phase_started = 0.0
        self._file_loader = None
        self._current_channel_id = 0
        self._current_channel_access_hash = 0
        self._fetch_mode = "search"
        self._deep_scan_started = False

        self._lang = "ru" if Locale.getDefault().getLanguage().startswith("ru") else "en"

        self._auto_begin_scheduled = False
        self._injected_btn = None
        self._banner_cell = None
        self._banner_dismissed = False
        self._actionbar_hooks_installed = False
        self._pulse_animator = None
        self._pulse_target = None
        self._results_dialog_holder = {"dialog": None}
        self._download_progress_base = PROGRESS_DL1_BASE
        self._download_progress_span = PROGRESS_DL1_SPAN
        self._updates = self._load_stored_updates()
        self._last_scan_exists = bool(self.get_setting("last_scan_done", False))
        self._plugins_delegate = None
        self._reconciling = False
        self._install_actionbar_hooks()
        self._register_plugins_observer()
        run_on_ui_thread(self._inject_icon_now)
        run_on_queue(self._reconcile_stored_updates, WORK_QUEUE, 500)
        if self.get_setting("auto_check", False):
            self._start_auto_check_flow()

    def _s(self, key, *args):
        text = STRINGS.get(self._lang, STRINGS["en"]).get(key, key)
        if args:
            return text.format(*args)
        return text

    def on_plugin_unload(self):
        if hasattr(self, "_author_helper"):
            self._author_helper.on_unload()
        self._stop_icon_pulse()
        self._unregister_plugins_observer()
        try:
            if self._injected_btn is not None and View is not None:
                self._injected_btn.setVisibility(View.GONE)
        except Exception:
            pass
        self._injected_btn = None
        try:
            if self._banner_cell is not None:
                parent = self._banner_cell.getParent()
                if parent is not None:
                    if hasattr(parent, "setViewVisible"):
                        parent.setViewVisible(self._banner_cell, False)
                    if hasattr(parent, "removeView"):
                        parent.removeView(self._banner_cell)
                elif View is not None:
                    self._banner_cell.setVisibility(View.GONE)
        except Exception:
            pass
        self._banner_cell = None
        self._dismiss_loading_dialog()
        self._dismiss_results_dialog()
        self._auto_check_pending = False
        self._wait_pending = False
        self._session += 1
        try:
            if self._conn_delegate is not None and NotificationCenter is not None:
                nc = getattr(self, "_conn_nc", None)
                if nc is None and get_notification_center is not None:
                    nc = get_notification_center()
                if nc is not None:
                    nc.removeObserver(self._conn_delegate, NotificationCenter.didUpdateConnectionState)
        except Exception:
            pass
        self._conn_delegate = None
        self._conn_nc = None

    def create_settings(self):
        try:
            items = self._inner_create_settings()
        except Exception:
            items = []
        if hasattr(self, '_author_helper'):
            return self._author_helper.append_settings(items)
        return items

    def _inner_create_settings(self):
        return [
            Header(text=self._s("plugin_name")),
            Text(
                text=self._s("check_button"),
                icon="msg_download",
                on_click=self._on_check_click,
                link_alias="check_updates"
            ),
            Switch(
                key="auto_check",
                text=self._s("auto_check"),
                default=False,
                subtext=self._s("auto_check_sub"),
                link_alias="auto_check_updates"
            ),
            Switch(
                key="scan_in_background",
                text=self._s("scan_in_background"),
                default=True,
                subtext=self._s("scan_in_background_sub"),
            ),
            Switch(
                key="show_badge",
                text=self._s("show_badge"),
                default=True,
                subtext=self._s("show_badge_sub"),
                on_change=self._on_badge_toggle
            ),
            Header(text=self._s("ignored_header")),
            Text(
                text=self._s("ignored_manage"),
                icon="msg_clear",
                subtext=self._ignored_summary(),
                on_click=self._on_manage_ignored,
            ),
            Header(text=self._s("channels_header")),
            Text(
                text=self._s("channels_edit"),
                icon="msg_channel",
                subtext=self._get_channels_subtext(),
                on_click=self._on_channels_click,
            ),
            Header(text=self._s("history_header")),
            Text(
                text=self._s("open_results"),
                icon="msg_archive",
                subtext=self._get_last_scan_summary(),
                on_click=self._on_open_last_scan,
                link_alias="last_scan_result"
            ),
            Divider(),
        ]

    def _get_last_scan_summary(self):
        if not self._last_scan_exists:
            return self._s("no_scan")
        updates_count = len(self._updates) if self._updates else 0
        if updates_count > 0:
            return self._s("updates_available", updates_count)
        return self._s("all_up_to_date")

    def _on_open_last_scan(self, view):
        if not self._last_scan_exists:
            BulletinHelper.show_info(self._s("no_scan"))
            return
        self._show_results_dialog()

    def _get_default_custom_channels_text(self):
        return DEFAULT_CHANNELS_TEXT

    def _get_saved_custom_channels_text(self):
        return self.get_setting("custom_channels", self._get_default_custom_channels_text())

    def _get_channels_subtext(self):
        channels = self._get_channels_to_check()
        if not channels:
            return self._s("channels_hint")
        text = "@" + " @".join(channels)
        if len(text) > 120:
            text = text[:117] + "..."
        return text

    def _dp(self, value):
        try:
            if AndroidUtilities is not None:
                return AndroidUtilities.dp(value)
        except Exception:
            pass
        return int(value * 3)

    def _on_channels_click(self, view):
        self._show_channels_mode_dialog()

    def _show_channels_mode_dialog(self):
        try:
            fragment = get_last_fragment()
            if not fragment:
                return
            activity = fragment.getParentActivity()
            if not activity:
                return

            from android.widget import LinearLayout, TextView
            from android.view import Gravity

            pal = _M3Palette.resolve(activity)
            sheet, root = _m3_create_sheet(activity, pal, focusable=False)

            title_tv = TextView(activity)
            title_tv.setText(self._s("channels_edit"))
            title_tv.setTextSize(22.0)
            title_tv.setTextColor(pal.onSurface)
            bold_tf = _m3_bold()
            if bold_tf is not None:
                title_tv.setTypeface(bold_tf)
            root.addView(title_tv)

            sub_tv = TextView(activity)
            sub_tv.setText(self._s("channels_choose_method"))
            sub_tv.setTextSize(14.0)
            sub_tv.setTextColor(pal.onSurfaceVariant)
            sub_tv.setPadding(0, _m3_dp(4), 0, _m3_dp(14))
            root.addView(sub_tv)

            current_sub = self._get_channels_subtext()
            if current_sub:
                cur_card = LinearLayout(activity)
                cur_card.setOrientation(LinearLayout.VERTICAL)
                cur_card.setBackground(_m3_shape(pal.surfaceContainer, 20, 20, pal.outlineVariant))
                cur_card.setPadding(_m3_dp(16), _m3_dp(12), _m3_dp(16), _m3_dp(12))
                cur_tv = TextView(activity)
                cur_tv.setText(current_sub)
                cur_tv.setTextSize(13.5)
                cur_tv.setTextColor(pal.onSurfaceVariant)
                cur_card.addView(cur_tv)
                c_lp = LinearLayout.LayoutParams(-1, -2)
                c_lp.bottomMargin = _m3_dp(14)
                root.addView(cur_card, c_lp)

            def open_picker(v):
                try:
                    sheet.dismiss()
                except Exception:
                    pass
                self._open_tg_channels_picker()

            def open_manual(v):
                try:
                    sheet.dismiss()
                except Exception:
                    pass
                self._show_channels_dialog()

            options = [
                (self._s("channels_open_tg_picker"), True, open_picker),
                (self._s("channels_enter_username"), False, open_manual),
            ]
            for idx, (label, is_primary, cb) in enumerate(options):
                top_r = 20 if idx == 0 else 6
                bot_r = 20 if idx == len(options) - 1 else 6
                bg = pal.primaryContainer if is_primary else pal.surfaceContainer
                fg = pal.onPrimaryContainer if is_primary else pal.onSurface
                rip = pal.rippleOnContainer if is_primary else pal.rippleOnSurface

                row = LinearLayout(activity)
                row.setOrientation(LinearLayout.HORIZONTAL)
                row.setGravity(Gravity.CENTER_VERTICAL)
                row.setBackground(_m3_ripple(bg, rip, top_r, bot_r, 0))
                row.setPadding(_m3_dp(18), _m3_dp(16), _m3_dp(18), _m3_dp(16))
                row.setClickable(True)
                row.setFocusable(True)

                lbl_tv = TextView(activity)
                lbl_tv.setText(label)
                lbl_tv.setTextSize(15.5)
                lbl_tv.setTextColor(fg)
                if bold_tf is not None:
                    lbl_tv.setTypeface(bold_tf)
                row.addView(lbl_tv, LinearLayout.LayoutParams(0, -2, 1.0))

                arrow_tv = TextView(activity)
                arrow_tv.setText("\u2192")
                arrow_tv.setTextSize(16.0)
                arrow_tv.setTextColor(fg)
                row.addView(arrow_tv)

                def _on_row(v, fn=cb):
                    _m3_haptic(v)
                    fn(v)

                row.setOnClickListener(OnClickListener(_on_row))
                r_lp = LinearLayout.LayoutParams(-1, -2)
                if idx < len(options) - 1:
                    r_lp.bottomMargin = _m3_dp(3)
                else:
                    r_lp.bottomMargin = _m3_dp(16)
                root.addView(row, r_lp)

            cancel_btn = _m3_pill_button(
                activity,
                self._s("cancel"),
                pal.surfaceContainerHigh,
                pal.onSurface,
                pal.rippleOnSurface,
                on_click=lambda v: sheet.dismiss(),
            )
            root.addView(cancel_btn, LinearLayout.LayoutParams(-1, -2))

            sheet.setCustomView(root)
            sheet.show()
        except Exception as e:
            log(f"Error showing channels mode dialog: {e}")
            self._show_channels_dialog()

    def _extract_chat_username(self, chat):
        if chat is None:
            return None
        uname = getattr(chat, "username", None)
        if uname:
            return str(uname).lstrip("@")
        try:
            usernames = getattr(chat, "usernames", None)
            if usernames is not None and usernames.size() > 0:
                for i in range(usernames.size()):
                    uobj = usernames.get(i)
                    if uobj is not None and getattr(uobj, "active", True):
                        val = getattr(uobj, "username", None)
                        if val:
                            return str(val).lstrip("@")
        except Exception:
            pass
        return None

    def _open_tg_channels_picker(self):
        try:
            fragment = get_last_fragment()
            if not fragment:
                return
            if jclass is None or dynamic_proxy is None:
                self._show_channels_dialog()
                return

            USA = jclass("org.telegram.ui.UsersSelectActivity")
            DelCls = None
            try:
                DelCls = jclass("org.telegram.ui.UsersSelectActivity$FilterUsersActivityDelegate")
            except Exception:
                DelCls = getattr(USA, "FilterUsersActivityDelegate", None)

            if USA is None or DelCls is None:
                self._show_channels_dialog()
                return

            from java.util import ArrayList
            from java.lang import Long as JLong

            current = [c.lower() for c in self._get_channels_to_check()]
            preselected = ArrayList()
            preselected_unames = set()
            mc = get_messages_controller()
            if mc is not None:
                try:
                    chats_map = mc.getChats()
                    if chats_map is not None:
                        chat_vals = chats_map.values().toArray()
                        for i in range(len(chat_vals)):
                            chat = chat_vals[i]
                            uname = self._extract_chat_username(chat)
                            if uname and uname.lower() in current:
                                cid = int(getattr(chat, "id", 0) or 0)
                                if cid > 0:
                                    preselected.add(JLong(-cid))
                                    preselected_unames.add(uname.lower())
                except Exception:
                    pass

            preserved = [c for c in self._get_channels_to_check() if c.lower() not in preselected_unames]

            picker = None
            try:
                picker = USA(True, preselected, 0)
            except Exception:
                try:
                    picker = USA(False, preselected, 0)
                except Exception:
                    picker = USA(0)

            try:
                picker.noChatTypes = True
            except Exception:
                pass
            try:
                picker.doNotNewChats = True
            except Exception:
                pass

            plugin_ref = self

            class _ChannelsDelegate(dynamic_proxy(DelCls)):
                def didSelectChats(self, ids, flags):
                    try:
                        picked = []
                        had_ids = False
                        controller = get_messages_controller()
                        if ids is not None and controller is not None:
                            for i in range(int(ids.size())):
                                did = int(ids.get(i))
                                had_ids = True
                                if did < 0:
                                    chat = controller.getChat(JLong(-did))
                                    uname = plugin_ref._extract_chat_username(chat)
                                    if uname and uname not in picked:
                                        picked.append(uname)
                        if had_ids and not picked:
                            run_on_ui_thread(lambda: BulletinHelper.show_error(plugin_ref._s("channels_no_username_selected")))
                            return
                        final = list(preserved)
                        for u in picked:
                            if u.lower() not in [x.lower() for x in final]:
                                final.append(u)
                        text = " ".join(final)
                        try:
                            plugin_ref.set_setting("custom_channels", text, reload_settings=True)
                        except Exception:
                            try:
                                plugin_ref.set_setting("custom_channels", text)
                            except Exception:
                                pass
                        plugin_ref._invalidate_full_scan()
                        run_on_ui_thread(lambda: BulletinHelper.show_info(plugin_ref._s("channels_saved")))
                    except Exception as ex:
                        log(f"Error in TG channels picker delegate: {ex}\n{traceback.format_exc()}")

            picker.setDelegate(_ChannelsDelegate())
            fragment.presentFragment(picker)
        except Exception as e:
            log(f"Error opening TG channels picker: {e}\n{traceback.format_exc()}")
            self._show_channels_dialog()

    def _get_pickable_channels(self):
        try:
            controller = get_messages_controller()
            if controller is None:
                return []
            chats_map = controller.getChats()
            if chats_map is None:
                return []
            chat_vals = chats_map.values().toArray()
            result = []
            for i in range(len(chat_vals)):
                chat = chat_vals[i]
                try:
                    if chat is None:
                        continue
                    if getattr(chat, "left", False):
                        continue
                    username = getattr(chat, "username", None)
                    if not username:
                        continue
                    title = getattr(chat, "title", None) or ("@" + str(username))
                    result.append({
                        "chat_id": int(getattr(chat, "id", 0)),
                        "title": str(title),
                        "username": str(username),
                    })
                except Exception:
                    continue
            result.sort(key=lambda c: c["title"].lower())
            return result
        except Exception as e:
            log(f"Error listing chats: {e}")
            return []

    def _show_channels_picker(self):
        try:
            fragment = get_last_fragment()
            if not fragment:
                return
            activity = fragment.getParentActivity()
            if not activity:
                return

            from android.widget import LinearLayout, ScrollView, TextView
            from android.view import Gravity

            pal = _M3Palette.resolve(activity)
            bold_tf = _m3_bold()
            sheet, root = _m3_create_sheet(activity, pal, focusable=False)

            chats = self._get_pickable_channels()
            picker_usernames = set(c["username"] for c in chats)

            header_row = LinearLayout(activity)
            header_row.setOrientation(LinearLayout.HORIZONTAL)
            header_row.setGravity(Gravity.CENTER_VERTICAL)

            title_tv = TextView(activity)
            title_tv.setText(self._s("channels_pick_title"))
            title_tv.setTextSize(22.0)
            title_tv.setTextColor(pal.onSurface)
            if bold_tf is not None:
                title_tv.setTypeface(bold_tf)
            header_row.addView(title_tv, LinearLayout.LayoutParams(0, -2, 1.0))

            count_view = TextView(activity)
            count_view.setTextSize(12.5)
            count_view.setTextColor(pal.onPrimaryContainer)
            if bold_tf is not None:
                count_view.setTypeface(bold_tf)
            count_view.setBackground(_m3_shape(pal.primaryContainer, 999, 999, 0))
            count_view.setPadding(_m3_dp(12), _m3_dp(5), _m3_dp(12), _m3_dp(5))
            header_row.addView(count_view)
            root.addView(header_row)

            hint = TextView(activity)
            hint.setText(self._s("channels_pick_hint"))
            hint.setTextSize(13.5)
            hint.setTextColor(pal.onSurfaceVariant)
            hint.setPadding(0, _m3_dp(4), 0, _m3_dp(12))
            root.addView(hint)

            scr = ScrollView(activity)
            scr.setVerticalScrollBarEnabled(False)
            lay = LinearLayout(activity)
            lay.setOrientation(LinearLayout.VERTICAL)
            scr.addView(lay)

            max_h = _m3_dp(360)
            try:
                dm = activity.getResources().getDisplayMetrics()
                max_h = int(dm.heightPixels * 0.50)
            except Exception:
                pass
            scr_lp = LinearLayout.LayoutParams(-1, -2)
            scr_lp.bottomMargin = _m3_dp(14)
            root.addView(scr, scr_lp)
            try:
                if len(chats) > 6:
                    scr_lp.height = max_h
                    scr.setLayoutParams(scr_lp)
            except Exception:
                pass

            current = self._get_channels_to_check()
            preserved = [u for u in current if u not in picker_usernames]
            selected = {u: (u in current) for u in (c["username"] for c in chats)}

            state = {"selected": selected, "preserved": preserved}

            def update_count():
                try:
                    n = sum(1 for v in selected.values() if v)
                    count_view.setText(self._s("channels_pick_selected", n))
                except Exception:
                    pass

            row_views = {}
            total = len(chats)
            for idx, chat in enumerate(chats):
                username = chat["username"]
                top_r = 20 if idx == 0 else 6
                bot_r = 20 if idx == total - 1 else 6

                row = LinearLayout(activity)
                row.setOrientation(LinearLayout.HORIZONTAL)
                row.setGravity(Gravity.CENTER_VERTICAL)
                row.setPadding(_m3_dp(16), _m3_dp(12), _m3_dp(14), _m3_dp(12))
                row.setClickable(True)
                row.setFocusable(True)

                left = LinearLayout(activity)
                left.setOrientation(LinearLayout.VERTICAL)
                title_view = TextView(activity)
                title_view.setText(chat["title"])
                title_view.setTextSize(15.0)
                title_view.setTextColor(pal.onSurface)
                if bold_tf is not None:
                    title_view.setTypeface(bold_tf)
                left.addView(title_view)

                user_view = TextView(activity)
                user_view.setText("@" + username)
                user_view.setTextSize(13.0)
                user_view.setTextColor(pal.onSurfaceVariant)
                left.addView(user_view)

                row.addView(left, LinearLayout.LayoutParams(0, -2, 1.0))

                mark = TextView(activity)
                mark.setGravity(Gravity.CENTER)
                mark.setTextSize(13.0)
                if bold_tf is not None:
                    mark.setTypeface(bold_tf)
                m_lp = LinearLayout.LayoutParams(_m3_dp(26), _m3_dp(26))
                m_lp.leftMargin = _m3_dp(10)
                row.addView(mark, m_lp)

                def _on_toggle(v, u=username):
                    _m3_haptic(v)
                    toggle(u)

                row.setOnClickListener(OnClickListener(_on_toggle))
                row_views[username] = (mark, row, top_r, bot_r)

                r_lp = LinearLayout.LayoutParams(-1, -2)
                if idx < total - 1:
                    r_lp.bottomMargin = _m3_dp(3)
                lay.addView(row, r_lp)

            if not chats:
                empty_card = LinearLayout(activity)
                empty_card.setOrientation(LinearLayout.VERTICAL)
                empty_card.setBackground(_m3_shape(pal.surfaceContainer, 20, 20, pal.outlineVariant))
                empty_card.setPadding(_m3_dp(18), _m3_dp(18), _m3_dp(18), _m3_dp(18))
                none_view = TextView(activity)
                none_view.setText(self._s("channels_none_available"))
                none_view.setTextSize(14.0)
                none_view.setTextColor(pal.onSurfaceVariant)
                none_view.setGravity(Gravity.CENTER)
                empty_card.addView(none_view)
                lay.addView(empty_card)

            def refresh_marks():
                for u, (mark, row, top_r, bot_r) in row_views.items():
                    try:
                        is_sel = bool(selected.get(u))
                        if is_sel:
                            row.setBackground(_m3_ripple(pal.primaryContainer, pal.rippleOnContainer, top_r, bot_r, 0))
                            mark.setText("\u2713")
                            mark.setTextColor(pal.onPrimary)
                            mark.setBackground(_m3_shape(pal.primary, 999, 999, 0))
                        else:
                            row.setBackground(_m3_ripple(pal.surfaceContainer, pal.rippleOnSurface, top_r, bot_r, 0))
                            mark.setText("")
                            mark.setBackground(_m3_shape(0x00000000, 999, 999, pal.outline))
                    except Exception:
                        pass

            def toggle(username):
                try:
                    selected[username] = not selected.get(username, False)
                    refresh_marks()
                    update_count()
                except Exception:
                    pass

            refresh_marks()
            update_count()

            manual_btn = _m3_pill_button(
                activity,
                self._s("channels_pick_manual"),
                pal.secondaryContainer,
                pal.onSecondaryContainer,
                pal.rippleOnSurface,
                on_click=lambda v: self._open_manual_channels(sheet),
            )
            mb_lp = LinearLayout.LayoutParams(-1, -2)
            mb_lp.bottomMargin = _m3_dp(10)
            root.addView(manual_btn, mb_lp)

            btn_row = LinearLayout(activity)
            btn_row.setOrientation(LinearLayout.HORIZONTAL)

            close_btn = _m3_pill_button(
                activity,
                self._s("close"),
                pal.surfaceContainerHigh,
                pal.onSurface,
                pal.rippleOnSurface,
                on_click=lambda v: sheet.dismiss(),
            )
            c_lp = LinearLayout.LayoutParams(0, -2, 1.0)
            if chats:
                c_lp.rightMargin = _m3_dp(8)
            btn_row.addView(close_btn, c_lp)

            if chats:
                save_btn = _m3_pill_button(
                    activity,
                    self._s("save"),
                    pal.primary,
                    pal.onPrimary,
                    pal.rippleOnPrimary,
                    on_click=lambda v: self._save_channels_picker(state, sheet),
                )
                btn_row.addView(save_btn, LinearLayout.LayoutParams(0, -2, 1.0))

            root.addView(btn_row, LinearLayout.LayoutParams(-1, -2))

            sheet.setCustomView(root)
            sheet.show()
            self._results_dialog_holder["dialog"] = sheet
        except Exception as e:
            log(f"Error showing channels picker: {e}\n{traceback.format_exc()}")
            self._show_channels_dialog()

    def _open_manual_channels(self, picker_dialog=None):
        try:
            if picker_dialog is not None:
                try:
                    picker_dialog.dismiss()
                except Exception:
                    pass
        except Exception:
            pass
        self._show_channels_dialog()

    def _save_channels_picker(self, state, dialog):
        try:
            selected = state.get("selected", {})
            preserved = state.get("preserved", [])
            final = list(preserved)
            for chat in self._get_pickable_channels():
                if selected.get(chat["username"]) and chat["username"] not in final:
                    final.append(chat["username"])
            text = " ".join(final)
            try:
                self.set_setting("custom_channels", text, reload_settings=True)
            except Exception:
                try:
                    self.set_setting("custom_channels", text)
                except Exception:
                    pass
            self._invalidate_full_scan()
            try:
                dialog.dismiss()
            except Exception:
                pass
            BulletinHelper.show_info(self._s("channels_saved"))
        except Exception as e:
            log(f"Error saving channels picker: {e}")

    def _show_channels_dialog(self):
        try:
            fragment = get_last_fragment()
            if not fragment:
                return
            activity = fragment.getParentActivity()
            if not activity:
                return

            from android.widget import EditText as AndroidEditText, LinearLayout, TextView

            pal = _M3Palette.resolve(activity)
            bold_tf = _m3_bold()
            sheet, root = _m3_create_sheet(activity, pal, focusable=True)

            title_tv = TextView(activity)
            title_tv.setText(self._s("channels_header"))
            title_tv.setTextSize(22.0)
            title_tv.setTextColor(pal.onSurface)
            if bold_tf is not None:
                title_tv.setTypeface(bold_tf)
            root.addView(title_tv)

            hint_tv = TextView(activity)
            hint_tv.setText(self._s("channels_hint"))
            hint_tv.setTextSize(13.5)
            hint_tv.setTextColor(pal.onSurfaceVariant)
            hint_tv.setPadding(0, _m3_dp(4), 0, _m3_dp(12))
            root.addView(hint_tv)

            current = self._get_saved_custom_channels_text()

            field = AndroidEditText(activity)
            field.setHint(self._s("channels_hint"))
            field.setSingleLine(False)
            field.setMinLines(3)
            field.setMaxLines(8)
            field.setTextSize(15.0)
            if current:
                field.setText(current)
            _m3_style_input(field, pal)
            f_lp = LinearLayout.LayoutParams(-1, -2)
            f_lp.bottomMargin = _m3_dp(16)
            root.addView(field, f_lp)

            btn_row = LinearLayout(activity)
            btn_row.setOrientation(LinearLayout.HORIZONTAL)

            cancel_btn = _m3_pill_button(
                activity,
                self._s("cancel"),
                pal.surfaceContainerHigh,
                pal.onSurface,
                pal.rippleOnSurface,
                on_click=lambda v: sheet.dismiss(),
            )
            c_lp = LinearLayout.LayoutParams(0, -2, 1.0)
            c_lp.rightMargin = _m3_dp(8)
            btn_row.addView(cancel_btn, c_lp)

            save_btn = _m3_pill_button(
                activity,
                self._s("save"),
                pal.primary,
                pal.onPrimary,
                pal.rippleOnPrimary,
                on_click=lambda v: self._save_channels_from_dialog(field, sheet),
            )
            btn_row.addView(save_btn, LinearLayout.LayoutParams(0, -2, 1.0))

            root.addView(btn_row, LinearLayout.LayoutParams(-1, -2))

            sheet.setCustomView(root)
            sheet.show()
        except Exception as e:
            log(f"Error showing channels dialog: {e}\n{traceback.format_exc()}")

    def _save_channels_from_dialog(self, field, dialog):
        text = ""
        try:
            text = str(field.getText().toString())
        except Exception:
            try:
                text = str(field.getText())
            except Exception:
                text = ""
        try:
            self.set_setting("custom_channels", text, reload_settings=True)
        except Exception:
            try:
                self.set_setting("custom_channels", text)
            except Exception:
                pass
        self._invalidate_full_scan()
        try:
            dialog.dismiss()
        except Exception:
            pass
        BulletinHelper.show_info(self._s("channels_saved"))

    def _invalidate_full_scan(self):
        try:
            self.set_setting("last_full_scan_ts", 0)
        except Exception:
            pass

    def _load_stored_updates(self):
        try:
            raw = self.get_setting("last_updates_json", "")
            if raw:
                data = json.loads(raw)
                if isinstance(data, list):
                    return data
        except Exception:
            pass
        return []

    def _store_last_results(self):
        try:
            self.set_setting("last_updates_json", json.dumps(self._updates))
            self.set_setting("last_scan_done", True)
        except Exception:
            pass

    def _install_actionbar_hooks(self):
        if self._actionbar_hooks_installed or find_class is None:
            return
        hook_all = getattr(self, "hook_all_methods", None)
        if hook_all is None:
            return
        try:
            dialogs_clazz = find_class("org.telegram.ui.DialogsActivity")
            if dialogs_clazz is None:
                return
            hook_all(dialogs_clazz, "createView", _DialogsCreateViewHook(self))
            hook_all(dialogs_clazz, "onResume", _DialogsResumeHook(self))
            hook_all(dialogs_clazz, "onBecomeFullyVisible", _DialogsVisibleHook(self))
            self._actionbar_hooks_installed = True
        except Exception:
            self._actionbar_hooks_installed = False

    def _is_main_dialogs_screen(self, fragment):
        try:
            if fragment is None:
                return False
            if fragment.getClass().getName() != "org.telegram.ui.DialogsActivity":
                return False
            try:
                fid = get_private_field(fragment, "folderId") if get_private_field is not None else getattr(fragment, "folderId", 0)
                if fid is not None and int(fid) != 0:
                    return False
            except Exception:
                pass
            try:
                only_sel = get_private_field(fragment, "onlySelect") if get_private_field is not None else getattr(fragment, "onlySelect", False)
                if bool(only_sel):
                    return False
            except Exception:
                pass
            return True
        except Exception:
            return False

    def _get_current_dialogs_fragment(self):
        try:
            if jclass is not None:
                LaunchActivity = jclass("org.telegram.ui.LaunchActivity")
                if hasattr(LaunchActivity, "getLastFragmentIncludeMainTabs"):
                    f = LaunchActivity.getLastFragmentIncludeMainTabs()
                    if f is not None and self._is_main_dialogs_screen(f):
                        return f
        except Exception:
            pass
        try:
            f = get_last_fragment()
            if f is not None and self._is_main_dialogs_screen(f):
                return f
        except Exception:
            pass
        return None

    def _inject_icon_now(self):
        try:
            fragment = self._get_current_dialogs_fragment()
            if fragment is None:
                return
            self._add_icon_to_fragment(fragment)
        except Exception:
            pass

    def _update_actionbar_icon(self):
        try:
            if self._injected_btn is not None and View is not None:
                self._injected_btn.setVisibility(View.GONE)
            self._stop_icon_pulse()
        except Exception:
            pass
        self._inject_icon_now()

    def _get_pulse_insets(self, item):
        try:
            w = int(item.getWidth()) if item is not None else 0
            h = int(item.getHeight()) if item is not None else 0
        except Exception:
            w = 0
            h = 0
        if w <= 0 or h <= 0:
            w = self._dp(48)
            h = self._dp(56)
        pad = self._dp(2)
        diff = h - w
        if diff > 0:
            top = (diff // 2) + pad
            bottom = (diff - diff // 2) + pad
            left = pad
            right = pad
            return left, top, right, bottom
        elif diff < 0:
            left = ((-diff) // 2) + pad
            right = ((-diff) - (-diff) // 2) + pad
            top = pad
            bottom = pad
            return left, top, right, bottom
        return pad, pad, pad, pad

    def _start_icon_pulse(self, item):
        if _PulseUpdateListener is None or ValueAnimator is None:
            return
        if self._pulse_animator is not None and self._pulse_target is item:
            return
        self._stop_icon_pulse()
        drawable = None
        if GradientDrawable is not None:
            try:
                drawable = GradientDrawable()
                drawable.setShape(GradientDrawable.OVAL)
                drawable.setColor(0)
                try:
                    drawable.mutate()
                except Exception:
                    pass
                applied_drawable = drawable
                if InsetDrawable is not None:
                    try:
                        left, top, right, bottom = self._get_pulse_insets(item)
                        applied_drawable = InsetDrawable(drawable, left, top, right, bottom)
                    except Exception:
                        applied_drawable = drawable
                item.setBackground(applied_drawable)
            except Exception:
                drawable = None
        try:
            anim = ValueAnimator.ofFloat(0.0, 1.0)
            anim.setDuration(PULSE_DURATION_MS)
            anim.setRepeatCount(ValueAnimator.INFINITE)
            anim.setRepeatMode(ValueAnimator.REVERSE)
            anim.addUpdateListener(_PulseUpdateListener(self, item, drawable))
            anim.start()
            self._pulse_animator = anim
            self._pulse_target = item
            if InsetDrawable is not None and drawable is not None and item is not None:
                def update_insets():
                    try:
                        if self._pulse_target is item:
                            left, top, right, bottom = self._get_pulse_insets(item)
                            item.setBackground(InsetDrawable(drawable, left, top, right, bottom))
                    except Exception:
                        pass
                try:
                    item.post(update_insets)
                except Exception:
                    pass
        except Exception:
            self._pulse_animator = None
            self._pulse_target = None
            try:
                item.setBackground(None)
            except Exception:
                pass

    def _stop_icon_pulse(self):
        anim = self._pulse_animator
        self._pulse_animator = None
        self._pulse_target = None
        if anim is not None:
            try:
                anim.cancel()
            except Exception:
                pass
        btn = self._injected_btn
        if btn is not None:
            try:
                btn.setBackground(None)
            except Exception:
                pass

    def _on_updates_reconciled(self):
        try:
            self._update_actionbar_icon()
            self._inject_icon_now()
        except Exception:
            pass

    def _reconcile_stored_updates(self):
        try:
            if not self._updates:
                return
            if getattr(self, "_reconciling", False):
                return
            self._reconciling = True
            try:
                local = self._get_local_plugins()
                kept = []
                changed = False
                for u in self._updates:
                    pid = u.get("plugin_id")
                    channel_ver = str(u.get("channel_version", ""))
                    li = local.get(pid)
                    if li is None:
                        # Plugin was deleted or uninstalled - remove from available updates
                        changed = True
                        if hasattr(self, "_up_to_date") and isinstance(self._up_to_date, list):
                            self._up_to_date = [item for item in self._up_to_date if item.get("plugin_id") != pid]
                        if hasattr(self, "_not_found") and isinstance(self._not_found, list):
                            self._not_found = [item for item in self._not_found if item.get("plugin_id") != pid]
                        continue

                    local_ver = str(li.get("version", ""))
                    if not self._version_is_newer(channel_ver, local_ver):
                        # Plugin was updated to current or newer version
                        changed = True
                        if hasattr(self, "_up_to_date") and isinstance(self._up_to_date, list):
                            self._up_to_date = [item for item in self._up_to_date if item.get("plugin_id") != pid]
                            self._up_to_date.append({
                                "plugin_id": pid,
                                "name": li.get("name") or u.get("name", pid),
                                "version": local_ver,
                                "channel_id": u.get("channel_id"),
                                "channel_username": u.get("channel_username"),
                                "message_id": u.get("message_id"),
                            })
                        continue
                    kept.append(u)
                if changed:
                    self._updates = kept
                    self._store_last_results()
                    run_on_ui_thread(self._on_updates_reconciled)
            finally:
                self._reconciling = False
        except Exception as e:
            self._reconciling = False
            log(f"Error in _reconcile_stored_updates: {e}")

    def _plural_updates(self, count, with_plugin=False):
        n = abs(int(count))
        if self._lang == "ru":
            mod100 = n % 100
            mod10 = n % 10
            if mod100 in (11, 12, 13, 14):
                form = "обновлений плагинов" if with_plugin else "обновлений"
            elif mod10 == 1:
                form = "обновление плагина" if with_plugin else "обновление"
            elif mod10 in (2, 3, 4):
                form = "обновления плагинов" if with_plugin else "обновления"
            else:
                form = "обновлений плагинов" if with_plugin else "обновлений"
            return f"{n} {form}"
        if with_plugin:
            return f"{n} plugin update" if n == 1 else f"{n} plugin updates"
        return f"{n} update" if n == 1 else f"{n} updates"

    def _dismiss_banner(self, top_panel, cell):
        self._banner_dismissed = True
        try:
            if top_panel is not None and cell is not None:
                if hasattr(top_panel, "setViewVisible"):
                    top_panel.setViewVisible(cell, False)
                elif View is not None:
                    cell.setVisibility(View.GONE)
        except Exception:
            pass

    def _add_icon_to_fragment(self, fragment):
        try:
            if self._injected_btn is not None and View is not None:
                try:
                    self._injected_btn.setVisibility(View.GONE)
                except Exception:
                    pass
                self._injected_btn = None
            self._stop_icon_pulse()

            if not self._is_main_dialogs_screen(fragment):
                return False
            if View is None or find_class is None or OnClickListener is None:
                return False

            top_panel = get_private_field(fragment, "topPanelLayout") if get_private_field is not None else None
            if top_panel is None:
                return False

            cell = None
            try:
                cell = top_panel.findViewWithTag("puc_updates_banner")
            except Exception:
                cell = None

            updates = getattr(self, "_updates", []) or []
            show = bool(self.get_setting("show_badge", True)) and bool(updates) and not bool(getattr(self, "_banner_dismissed", False))

            if cell is None:
                if not show:
                    return True
                hint_cls = find_class("org.telegram.ui.Cells.DialogsHintCell")
                if hint_cls is None:
                    return False
                ctx = top_panel.getContext()
                if ctx is None:
                    return False
                cell = hint_cls(ctx)
                try:
                    cell.setTag("puc_updates_banner")
                except Exception:
                    pass
                try:
                    if Theme is not None:
                        cell.setBackground(Theme.getSelectorDrawable(False))
                except Exception:
                    pass
                top_panel.addView(cell)

            self._banner_cell = cell

            if show:
                title = self._s("banner_title")
                sub = f"{self._plural_updates(len(updates), with_plugin=False)} \u00B7 {self._s('banner_tap_hint')}"
                try:
                    cell.setText(title, sub, False, False)
                except Exception:
                    try:
                        cell.setText(title, sub)
                    except Exception:
                        pass
                cell.setOnClickListener(OnClickListener(lambda v: (_m3_haptic(v), self._show_results_dialog())))
                try:
                    cell.setOnCloseListener(OnClickListener(lambda v, tp=top_panel, c=cell: (_m3_haptic(v), self._dismiss_banner(tp, c))))
                except Exception:
                    pass
                try:
                    cell.updateColors()
                except Exception:
                    pass
                try:
                    if hasattr(top_panel, "setViewVisible"):
                        top_panel.setViewVisible(cell, True)
                    else:
                        cell.setVisibility(View.VISIBLE)
                except Exception:
                    pass
            else:
                try:
                    if hasattr(top_panel, "setViewVisible"):
                        top_panel.setViewVisible(cell, False)
                    else:
                        cell.setVisibility(View.GONE)
                except Exception:
                    pass
            return True
        except Exception as e:
            log(f"Error updating main screen banner: {e}")
            return False

    def _on_badge_toggle(self, enabled):
        run_on_ui_thread(self._inject_icon_now)

    def _on_check_click(self, view):
        if self._checking:
            if not self._silent_mode and self._progress > 0 and time.time() - getattr(self, "_check_started_ts", 0) < 60.0:
                self._show_loading_dialog()
                return
            self._end_check()
        self._silent_mode = False
        self._progress = 0
        self._progress_ts = 0
        self._last_progress_message = self._s("reading_plugins")
        self._show_loading_dialog()
        self._run_bg(self._start_check, 0)

    def _start_queued_check(self):
        run_on_queue(self._start_check, WORK_QUEUE, 0)

    def _start_auto_check_flow(self):
        try:
            if time.time() - float(self.get_setting("last_check_ts", 0) or 0) < AUTO_CHECK_MIN_INTERVAL_S:
                return
        except Exception:
            pass
        self._silent_mode = True
        self._auto_check_pending = True
        self._register_conn_observer()
        if self._is_online():
            self._schedule_delayed_auto_begin()
        elif _ConnectionStateDelegate is None:
            self._wait_for_connection(self._schedule_delayed_auto_begin, lambda: None)

    def _schedule_delayed_auto_begin(self):
        if not self._auto_check_pending or self._auto_begin_scheduled:
            return
        self._auto_begin_scheduled = True
        scheduled_session = self._session

        def begin():
            self._auto_begin_scheduled = False
            if not self._auto_check_pending or self._checking:
                return
            if self._session != scheduled_session:
                return
            if not self._is_online():
                return
            try:
                if time.time() - float(self.get_setting("last_check_ts", 0) or 0) < AUTO_CHECK_MIN_INTERVAL_S:
                    self._auto_check_pending = False
                    return
            except Exception:
                pass
            self._auto_check_pending = False
            self._silent_mode = True
            run_on_queue(self._start_check, WORK_QUEUE, 0)

        run_on_queue(begin, WORK_QUEUE, AUTO_CHECK_DELAY_MS)

    def _register_plugins_observer(self):
        try:
            if getattr(self, "_plugins_delegate", None) is not None:
                return
            if NotificationCenter is None or _PluginsUpdatedDelegate is None:
                return
            plugins_updated_id = getattr(NotificationCenter, "pluginsUpdated", None)
            if plugins_updated_id is None:
                return
            delegate = _PluginsUpdatedDelegate(self)
            self._plugins_delegate = delegate
            try:
                NotificationCenter.getGlobalInstance().addObserver(delegate, int(plugins_updated_id))
            except Exception:
                pass
            try:
                if get_notification_center is not None:
                    nc = get_notification_center()
                    if nc is not None and nc != NotificationCenter.getGlobalInstance():
                        nc.addObserver(delegate, int(plugins_updated_id))
            except Exception:
                pass
        except Exception as e:
            log(f"Error registering plugins observer: {e}")

    def _unregister_plugins_observer(self):
        delegate = getattr(self, "_plugins_delegate", None)
        if delegate is None or NotificationCenter is None:
            return
        plugins_updated_id = getattr(NotificationCenter, "pluginsUpdated", None)
        if plugins_updated_id is not None:
            try:
                NotificationCenter.getGlobalInstance().removeObserver(delegate, int(plugins_updated_id))
            except Exception:
                pass
            try:
                if get_notification_center is not None:
                    nc = get_notification_center()
                    if nc is not None:
                        nc.removeObserver(delegate, int(plugins_updated_id))
            except Exception:
                pass
        self._plugins_delegate = None

    def _on_plugins_updated_notification(self):
        if getattr(self, "_updates", None):
            run_on_queue(self._reconcile_stored_updates, WORK_QUEUE, 100)

    def _register_conn_observer(self):
        try:
            if _ConnectionStateDelegate is None or get_notification_center is None or NotificationCenter is None:
                return
            nc = get_notification_center()
            if nc is None:
                return
            self._conn_delegate = _ConnectionStateDelegate(self)
            self._conn_nc = nc
            nc.addObserver(self._conn_delegate, NotificationCenter.didUpdateConnectionState)
        except Exception:
            self._conn_delegate = None
            self._conn_nc = None

    def _wait_for_connection(self, callback, on_timeout=None):
        attempts = max(int(CONNECTION_WAIT_TIMEOUT_S * 1000.0 / CONNECTION_POLL_MS), 1)

        def tick(remaining):
            if not self._wait_pending:
                return
            if self._is_online():
                self._wait_pending = False
                callback()
                return
            if remaining <= 0:
                self._wait_pending = False
                if on_timeout is not None:
                    on_timeout()
                else:
                    callback()
                return
            run_on_queue(lambda: tick(remaining - 1), WORK_QUEUE, CONNECTION_POLL_MS)

        self._wait_pending = True
        if self._is_online():
            self._wait_pending = False
            callback()
            return
        run_on_queue(lambda: tick(attempts), WORK_QUEUE, 0)

    def _on_connection_state(self):
        if not self._auto_check_pending:
            return
        if self._is_online():
            self._schedule_delayed_auto_begin()

    def _is_online(self):
        try:
            if get_connections_manager is None:
                return True
            manager = get_connections_manager()
            if manager is None:
                return True
            get_state = getattr(manager, "getConnectionState", None)
            if get_state is None:
                return True
            return int(get_state()) in ONLINE_CONNECTION_STATES
        except Exception:
            return True

    def _run_bg(self, fn, delay_ms=0):
        res = None
        try:
            res = run_on_queue(fn, WORK_QUEUE, delay_ms)
        except Exception as e:
            log(f"run_on_queue error ({WORK_QUEUE}): {e}")
        if res is None and WORK_QUEUE != PLUGINS_QUEUE:
            try:
                res = run_on_queue(fn, PLUGINS_QUEUE, delay_ms)
            except Exception as e:
                log(f"run_on_queue fallback error (PLUGINS_QUEUE): {e}")
        if res is None:
            def runner():
                if delay_ms > 0:
                    time.sleep(delay_ms / 1000.0)
                try:
                    fn()
                except Exception as ex:
                    log(f"bg thread error: {ex}\n{traceback.format_exc()}")
            threading.Thread(target=runner, daemon=True).start()

    def _start_check(self):
        with self._lock:
            if self._checking:
                return
            self._checking = True
            self._check_started_ts = time.time()
        try:
            self._start_check_inner()
        except Exception as e:
            log(f"Fatal error in _start_check: {e}\n{traceback.format_exc()}")
            self._end_check()
            if not self._silent_mode:
                run_on_ui_thread(self._dismiss_loading_dialog)
                run_on_ui_thread(lambda: BulletinHelper.show_error(f"Error: {e}"))

    def _start_check_inner(self):
        self._session += 1
        self._session_at_start = self._session
        p_norm = getattr(FileLoader, "PRIORITY_NORMAL", 0)
        p_high = getattr(FileLoader, "PRIORITY_HIGH", 1)
        self._download_priority = p_norm if self._silent_mode else p_high
        self._incremental_since = 0
        if self._silent_mode:
            try:
                last_ts = float(self.get_setting("last_check_ts", 0) or 0)
                last_full = float(self.get_setting("last_full_scan_ts", 0) or 0)
            except Exception:
                last_ts = 0.0
                last_full = 0.0
            # the incremental window only sees posts newer than the previous
            # check, so a periodically repeated full scan recovers anything
            # that was ever missed (channel error, cancelled check, clock skew)
            if last_ts > 0 and time.time() - last_full < FULL_SCAN_MIN_INTERVAL_S:
                self._incremental_since = max(0, int(last_ts - INCREMENTAL_SLACK_S))
        self._fetch_mode = "search"
        self._deep_scan_started = False
        self._pending_results_on_resume = False
        self._pending_results_silent = False
        self._new_cache_entries = {}
        self._updates = []
        self._up_to_date = []
        self._not_found = []
        self._channel_plugins = {}
        self._channel_statuses = {}
        self._all_channel_files = []
        self._channel_queue = deque()
        self._active_channel_states = {}
        self._completed_channels_count = 0
        self._pending_downloads = deque()
        self._in_flight = {}
        self._poll_scheduled = False
        self._finalize_triggered = False
        self._files_downloaded = 0
        self._total_files_to_download = 0
        self._download_failures = 0

        self._set_progress(2, self._s("reading_plugins"))
        try:
            local_plugins = self._get_local_plugins()
            self._cache_data = self._load_cache()
        except Exception as e:
            log(f"Error reading plugins: {e}\n{traceback.format_exc()}")
            local_plugins = {}
            self._cache_data = {"channels": {}}

        if not local_plugins:
            self._end_check()
            if not self._silent_mode:
                run_on_ui_thread(self._dismiss_loading_dialog)
                run_on_ui_thread(lambda: self._show_simple_result(self._s("no_plugins")))
            return

        self._local_plugins = local_plugins
        channels = self._get_channels_to_check()
        if not channels:
            self._end_check()
            if not self._silent_mode:
                run_on_ui_thread(self._dismiss_loading_dialog)
                run_on_ui_thread(lambda: self._show_simple_result(self._s("no_channels")))
            return

        self._channels_to_check = channels
        self._total_channels = len(channels)
        self._set_progress(5, self._s("found_plugins", len(local_plugins), self._total_channels))
        self._start_channel_queue(channels)

    def _end_check(self):
        with self._lock:
            self._checking = False
        self._wait_pending = False
        self._updating_all = False
        self._session += 1

    def _session_changed(self):
        return self._session != self._session_at_start

    def _send_tg_request(self, req, fn):
        try:
            send_request(req, fn)
        except TypeError:
            try:
                send_request(req, RequestCallback(fn))
            except Exception as e:
                log(f"send_request fallback failed: {e}\n{traceback.format_exc()}")
                raise

    def _start_channel_queue(self, channels):
        with self._lock:
            self._channel_queue = deque(
                {
                    "username": ch,
                    "index": idx,
                    "channel_id": 0,
                    "access_hash": 0,
                    "messages": [],
                    "error": None,
                    "pages": 0,
                    "offset_id": 0,
                    "token": 0,
                    "done": False,
                }
                for idx, ch in enumerate(channels)
            )
            self._active_channel_states = {}
            self._completed_channels_count = 0
            self._total_channels = len(channels)
        self._pump_channel_queue()

    def _pump_channel_queue(self):
        if self._session_changed():
            return
        to_start = []
        all_done = False
        with self._lock:
            while len(self._active_channel_states) < MAX_CONCURRENT_CHANNELS and self._channel_queue:
                st = self._channel_queue.popleft()
                self._active_channel_states[st["username"]] = st
                to_start.append(st)
            if not self._channel_queue and not self._active_channel_states:
                all_done = True
        for st in to_start:
            self._resolve_channel_state(st)
        if all_done:
            self._start_downloading_all_files()

    def _schedule_state_watchdog(self, state, step_name, expected_token, timeout_s=30.0):
        expected_session = self._session

        def watchdog():
            if self._session != expected_session or state.get("done") or state.get("token") != expected_token:
                return
            log(f"Channel request timeout for @{state['username']} during {step_name}")
            state["error"] = "timeout"
            self._finish_channel_state(state)
        run_on_queue(watchdog, WORK_QUEUE, int(timeout_s * 1000.0))

    def _resolve_channel_state(self, state):
        if self._session_changed() or state.get("done"):
            return
        channel = state["username"]
        with self._lock:
            done_n = self._completed_channels_count
        total = max(self._total_channels, 1)
        if self._fetch_mode == "history":
            chan_pct = PROGRESS_DEEP_BASE + int(PROGRESS_DEEP_SPAN * done_n / total)
            self._set_progress(chan_pct, self._s("deep_scan_channel", channel, min(done_n + 1, total), total))
        else:
            chan_pct = PROGRESS_SEARCH_BASE + int(PROGRESS_SEARCH_SPAN * done_n / total)
            self._set_progress(chan_pct, self._s("resolving_channel", channel, min(done_n + 1, total), total))

        state["token"] += 1
        req_token = state["token"]
        self._schedule_state_watchdog(state, "resolve", req_token)
        try:
            req = _tl_new_compat("org.telegram.tlgen.TLMethod_contacts_resolveUsername", "org.telegram.tgnet.TLRPC$TL_contacts_resolveUsername")
            if req is None:
                raise RuntimeError("resolveUsername unavailable")
            req.username = channel
            self._send_tg_request(req, lambda r, e, s=state, tok=req_token: self._on_channel_resolved(s, r, e, tok))
        except Exception as e:
            log(f"Error resolving channel {channel}: {e}\n{traceback.format_exc()}")
            state["error"] = "resolve error"
            self._finish_channel_state(state)

    def _on_channel_resolved(self, state, response, error, req_token):
        if self._session_changed() or state.get("done") or state.get("token") != req_token:
            return
        try:
            if error is not None or response is None:
                state["error"] = self._error_text(error, "resolve failed")
                self._finish_channel_state(state)
                return

            chats = getattr(response, "chats", None)
            users = getattr(response, "users", None)

            if chats is not None and chats.size() > 0:
                get_messages_controller().putChats(chats, False)
            if users is not None and users.size() > 0:
                get_messages_controller().putUsers(users, False)

            if chats is None or chats.size() == 0:
                if users is not None and users.size() > 0:
                    state["error"] = "not a channel (bot or user)"
                else:
                    state["error"] = "no access, join the channel if it is private"
                self._finish_channel_state(state)
                return

            channel = chats.get(0)
            state["channel_id"] = channel.id
            state["access_hash"] = channel.access_hash

            with self._lock:
                done_n = self._completed_channels_count
            frac = min((done_n + 0.4) / max(self._total_channels, 1), 1.0)
            if self._fetch_mode == "history":
                chan_pct = PROGRESS_DEEP_BASE + int(PROGRESS_DEEP_SPAN * frac)
            else:
                chan_pct = PROGRESS_SEARCH_BASE + int(PROGRESS_SEARCH_SPAN * frac)
            self._set_progress(chan_pct, self._s("searching_channel", state["username"]))
            self._fetch_channel_documents(state, 0)

        except Exception as e:
            log(f"Error in channel resolution: {e}\n{traceback.format_exc()}")
            state["error"] = "resolve error"
            self._finish_channel_state(state)

    def _fetch_channel_documents(self, state, offset_id):
        if self._session_changed() or state.get("done"):
            return
        state["pages"] += 1
        state["offset_id"] = int(offset_id or 0)
        if self._fetch_mode == "history":
            if state["pages"] > MAX_DEEP_SCAN_PAGES:
                state["error"] = "too many history pages"
                self._finish_channel_state(state)
                return
        elif state["pages"] > MAX_HISTORY_PAGES:
            state["error"] = "too many search pages"
            self._finish_channel_state(state)
            return

        with self._lock:
            done_n = self._completed_channels_count
        frac = min((done_n + 0.4) / max(self._total_channels, 1), 1.0)
        try:
            peer = _tl_new_compat("org.telegram.tlgen.TLGen_InputPeer_inputPeerChannel", "org.telegram.tgnet.TLRPC$TL_inputPeerChannel")
            if peer is None:
                raise RuntimeError("inputPeerChannel unavailable")
            peer.channel_id = state["channel_id"]
            peer.access_hash = state["access_hash"]

            if self._fetch_mode == "history":
                self._set_progress(PROGRESS_DEEP_BASE + int(PROGRESS_DEEP_SPAN * frac), self._s("deep_scan_page", state["username"], state["pages"]))
                req = _tl_new_compat("org.telegram.tlgen.TLMethod_messages_getHistory", "org.telegram.tgnet.TLRPC$TL_messages_getHistory")
                if req is None:
                    raise RuntimeError("getHistory unavailable")
                req.peer = peer
                req.offset_id = offset_id
                req.offset_date = 0
                req.add_offset = 0
                req.limit = HISTORY_PAGE_LIMIT
                req.max_id = 0
                req.min_id = 0
                req.hash = 0
            else:
                self._set_progress(PROGRESS_SEARCH_BASE + int(PROGRESS_SEARCH_SPAN * frac), self._s("searching_page", state["username"], state["pages"]))
                req = _tl_new_compat("org.telegram.tlgen.TLMethod_messages_search", "org.telegram.tgnet.TLRPC$TL_messages_search")
                if req is None:
                    raise RuntimeError("search unavailable")
                req.limit = HISTORY_PAGE_LIMIT
                # empty query + document filter returns every document in
                # the channel regardless of caption text (server-side search
                # matches captions, not file names); .plugin files are
                # filtered locally by file name
                req.q = ""
                req.filter = _tl_new_compat("org.telegram.tlgen.TLGen_MessagesFilter_inputMessagesFilterDocument", "org.telegram.tgnet.TLRPC$TL_inputMessagesFilterDocument")
                req.min_date = self._incremental_since
                req.max_date = 0
                req.offset_id = offset_id
                req.add_offset = 0
                req.max_id = 0
                req.min_id = 0
                req.hash = 0
                req.from_id = None
                req.saved_peer_id = None
                req.saved_reaction = None
                req.top_msg_id = 0
                req.flags = 0
                req.peer = peer

            state["token"] += 1
            req_token = state["token"]
            self._schedule_state_watchdog(state, f"fetch page {state['pages']}", req_token)
            self._send_tg_request(req, lambda r, e, s=state, tok=req_token: self._on_documents_fetched(s, r, e, tok))
        except Exception as e:
            log(f"Error searching documents: {e}\n{traceback.format_exc()}")
            state["error"] = "search failed"
            self._finish_channel_state(state)

    def _on_documents_fetched(self, state, response, error, req_token):
        if self._session_changed() or state.get("done") or state.get("token") != req_token:
            return
        try:
            if error is not None or response is None:
                state["error"] = self._error_text(error, "search failed")
                self._finish_channel_state(state)
                return

            messages = response.messages
            if messages is None:
                self._finish_channel_state(state)
                return

            size = messages.size()
            if size > 0:
                for i in range(size):
                    state["messages"].append(messages.get(i))
            state["total_fetched"] = int(state.get("total_fetched", 0)) + size
            total_count = int(getattr(response, "count", 0) or 0)
            if size >= HISTORY_PAGE_LIMIT:
                state["short_streak"] = 0
            else:
                state["short_streak"] = int(state.get("short_streak", 0)) + 1

            should_continue = False
            if size >= HISTORY_PAGE_LIMIT:
                should_continue = True
            elif size > 0 and total_count > 0 and state["total_fetched"] < total_count and state["short_streak"] < 3:
                should_continue = True

            if should_continue:
                last_id = int(messages.get(size - 1).id)
                prev_offset = int(state.get("offset_id", 0) or 0)
                if last_id <= 0 or (prev_offset > 0 and last_id >= prev_offset):
                    self._finish_channel_state(state)
                    return
                self._fetch_channel_documents(state, last_id)
            else:
                self._finish_channel_state(state)

        except Exception as e:
            log(f"Error processing search results: {e}")
            state["error"] = "search parse error"
            self._finish_channel_state(state)

    def _finish_channel_state(self, state):
        if self._session_changed():
            return
        with self._lock:
            if state.get("done"):
                return
            state["done"] = True
            state["token"] += 1
            self._active_channel_states.pop(state["username"], None)
            self._completed_channels_count += 1
            done_n = self._completed_channels_count
        try:
            username = state["username"] or ""
            files = self._collect_channel_files(state)
            log(f"Channel @{username}: {len(state.get('messages', []))} msgs, {len(files)} plugin files, pages={state.get('pages', 0)}, err={state.get('error')}")
            with self._lock:
                self._channel_statuses[username] = {
                    "error": state.get("error"),
                    "files": len(files),
                }
            total = max(self._total_channels, 1)
            if self._fetch_mode == "history":
                pct = PROGRESS_DEEP_BASE + int(PROGRESS_DEEP_SPAN * done_n / total)
            else:
                pct = PROGRESS_SEARCH_BASE + int(PROGRESS_SEARCH_SPAN * done_n / total)
            self._set_progress(pct, self._s("searching_channel", username))
        except Exception as e:
            log(f"Error finishing channel: {e}")
        self._pump_channel_queue()

    def _collect_channel_files(self, state):
        seen = {}
        username = state.get("username") or ""
        channel_id = state.get("channel_id") or 0
        try:
            for msg in state.get("messages", []):
                media = getattr(msg, "media", None)
                if media is None:
                    continue
                doc = getattr(media, "document", None)
                if doc is None:
                    continue

                filename = self._get_document_filename(doc)
                if not filename or not filename.lower().endswith((".plugin", ".elyx", ".eaf")):
                    continue

                doc_id = int(doc.id)
                key = (filename, doc_id)
                existing = seen.get(key)
                if existing is None or msg.id > existing["message_id"]:
                    seen[key] = {
                        "filename": filename,
                        "doc_id": int(doc.id),
                        "date": int(getattr(msg, "date", 0) or 0),
                        "message_id": int(msg.id),
                        "channel_id": channel_id,
                        "channel_username": username,
                        "document": doc,
                        "message": msg,
                    }
        except Exception as e:
            log(f"Error collecting channel files: {e}")

        old_channel_cache = self._cache_data.get("channels", {}).get(username, {})

        collected = []
        for _key, e in seen.items():
            cached = None
            docs_cache = old_channel_cache.get(e["filename"])
            if isinstance(docs_cache, dict):
                docs = docs_cache.get("docs")
                if isinstance(docs, dict):
                    cached = docs.get(str(e["doc_id"]))
            if cached is not None and cached.get("plugin_id") and cached.get("version"):
                e["cached"] = True
                e["plugin_id"] = cached["plugin_id"]
                e["version"] = cached["version"]
                e["name"] = cached.get("name") or ""
            else:
                e["cached"] = False
            collected.append(e)
        if collected:
            with self._lock:
                self._all_channel_files.extend(collected)

        return seen

    def _norm_match_token(self, text):
        try:
            return re.sub(r"[^a-z0-9]+", "", str(text or "").lower())
        except Exception:
            return ""

    def _build_local_match_tokens(self):
        tokens = set()
        for pid, info in (self._local_plugins or {}).items():
            for raw in (pid, (info or {}).get("name"), os.path.splitext(os.path.basename(str((info or {}).get("path") or "")))[0]):
                t = self._norm_match_token(raw)
                if len(t) >= 3:
                    tokens.add(t)
        return tokens

    def _entry_matches_local(self, entry, tokens):
        if not tokens:
            return True
        fname_stem = os.path.splitext(str(entry.get("filename") or ""))[0]
        fn_norm = self._norm_match_token(fname_stem)
        msg = entry.get("message")
        cap_raw = ""
        try:
            cap_raw = str(getattr(msg, "message", "") or "")
        except Exception:
            cap_raw = ""
        cap_norm = self._norm_match_token(cap_raw)
        for tok in tokens:
            if tok and (tok in fn_norm or (cap_norm and tok in cap_norm)):
                return True
        return False

    def _get_downloaded_file_path(self, file_loader, doc):
        if file_loader is None or doc is None:
            return None
        expected = max(int(getattr(doc, "size", 0) or 0), 1)
        for use_cache in (False, True):
            try:
                fp = file_loader.getPathToAttach(doc, use_cache) if use_cache else file_loader.getPathToAttach(doc)
                if fp is not None and fp.exists() and fp.length() >= expected:
                    return fp
            except Exception:
                continue
        return None

    def _start_downloading_all_files(self):
        if self._session_changed():
            return
        try:
            self._file_loader = get_file_loader()
        except Exception:
            self._file_loader = None

        self._pending_downloads = deque()
        self._tier2_downloads = deque()
        self._tier2_started = False
        self._in_flight = {}
        self._poll_scheduled = False
        self._finalize_triggered = False
        self._download_phase_started = time.time()
        if self._fetch_mode == "history":
            self._download_progress_base = PROGRESS_DL2_BASE
            self._download_progress_span = PROGRESS_DL2_SPAN
        else:
            self._download_progress_base = PROGRESS_DL1_BASE
            self._download_progress_span = PROGRESS_DL1_SPAN

        # First process all cached entries (0 network cost), then check any
        # uncached files already present on disk (0 network cost). Remaining
        # downloads are prioritized so files matching installed plugins (by
        # filename or caption) are downloaded newest-first in Stage 1; other
        # uncached files are deferred to Stage 2 (and only fetched if some
        # installed plugins remain not found).
        best_entries = {}
        cached_count = 0
        for entry in self._all_channel_files:
            try:
                if entry.get("cached"):
                    try:
                        if self._file_loader is not None and entry.get("document") is not None:
                            fp = self._get_downloaded_file_path(self._file_loader, entry["document"])
                            if fp is not None:
                                entry["file_path"] = str(fp)
                    except Exception:
                        pass
                    self._record_channel_result(entry, entry.get("version"), entry.get("name") or entry["filename"], entry.get("plugin_id"))
                    cached_count += 1
                    continue
                key = (entry["channel_username"], entry["filename"], entry["doc_id"])
                current = best_entries.get(key)
                if current is None or entry["message_id"] > current["message_id"]:
                    best_entries[key] = entry
            except Exception:
                continue

        match_tokens = self._build_local_match_tokens()
        tier1 = []
        tier2 = []
        on_disk_count = 0
        self._download_failures = 0
        seen_doc_ids = set()
        for entry in best_entries.values():
            doc_id = entry.get("doc_id")
            if doc_id is not None and doc_id in seen_doc_ids:
                continue
            if doc_id is not None:
                seen_doc_ids.add(doc_id)

            fp = self._get_downloaded_file_path(self._file_loader, entry.get("document"))
            if fp is not None:
                self._handle_file_done(fp, entry)
                on_disk_count += 1
                continue

            if self._entry_matches_local(entry, match_tokens):
                tier1.append(entry)
            else:
                tier2.append(entry)

        tier1.sort(key=lambda e: int(e.get("message_id", 0) or 0), reverse=True)
        tier2.sort(key=lambda e: int(e.get("message_id", 0) or 0), reverse=True)
        if len(tier2) > MAX_TIER2_DOWNLOADS:
            tier2 = tier2[:MAX_TIER2_DOWNLOADS]

        self._pending_downloads = deque(tier1)
        self._tier2_downloads = deque(tier2)
        self._total_files_to_download = len(self._pending_downloads)
        self._files_downloaded = 0
        log(f"Download queue: cached={cached_count}, on_disk={on_disk_count}, on_disk_fail={self._download_failures}, tier1={len(tier1)}, tier2={len(tier2)}")

        if not self._pending_downloads:
            self._finish_downloads_phase()
            return

        self._set_progress(self._download_progress_base, self._s("downloading_files", self._total_files_to_download))
        self._schedule_poll()

    def _schedule_poll(self):
        if self._poll_scheduled or self._finalize_triggered:
            return
        self._poll_scheduled = True
        run_on_queue(self._poll_downloads, WORK_QUEUE, POLL_INTERVAL_MS)

    def _poll_downloads(self):
        self._poll_scheduled = False
        if self._session_changed() or self._finalize_triggered:
            return

        file_loader = self._file_loader
        if file_loader is None:
            try:
                file_loader = get_file_loader()
                self._file_loader = file_loader
            except Exception:
                file_loader = None
        if file_loader is None:
            self._finish_downloads_phase()
            return

        batch = list(self._pending_downloads)[:FILES_PER_POLL]
        completed_ids = set()
        for entry in batch:
            doc = entry["document"]
            file_path = self._get_downloaded_file_path(file_loader, doc)
            if file_path is not None:
                completed_ids.add(id(entry))
                self._in_flight.pop(id(entry), None)
                self._handle_file_done(file_path, entry)
                continue

            if id(entry) not in self._in_flight:
                if len(self._in_flight) < MAX_CONCURRENT_DOWNLOADS:
                    try:
                        file_loader.loadFile(doc, entry["message"], self._download_priority, 0)
                        self._in_flight[id(entry)] = True
                    except Exception as e:
                        log(f"loadFile error: {e}")
                        entry["attempts"] = entry.get("attempts", 0) + 1
                else:
                    continue
            else:
                entry["attempts"] = entry.get("attempts", 0) + 1
                if entry["attempts"] >= MAX_DOWNLOAD_ATTEMPTS:
                    completed_ids.add(id(entry))
                    self._in_flight.pop(id(entry), None)
                    self._files_downloaded += 1
                    self._download_failures += 1
                    log(f"Download timeout: @{entry.get('channel_username')} {entry.get('filename')} doc={entry.get('doc_id')} size={getattr(doc, 'size', 0)}")
                    continue
                if entry["attempts"] % RELOAD_EVERY_ATTEMPTS == 0:
                    try:
                        file_loader.loadFile(doc, entry["message"], self._download_priority, 0)
                    except Exception:
                        pass

        if completed_ids:
            self._pending_downloads = deque(
                e for e in self._pending_downloads if id(e) not in completed_ids
            )

        finished = self._total_files_to_download - len(self._pending_downloads)
        self._set_progress(
            self._download_progress_base + int(self._download_progress_span * finished / max(self._total_files_to_download, 1)),
            self._s("downloading_progress", finished, self._total_files_to_download),
        )

        if not self._pending_downloads:
            self._finish_downloads_phase()
            return
        if getattr(self, "_tier2_started", False):
            missing = [pid for pid in (self._local_plugins or {}) if pid not in (self._channel_plugins or {})]
            if not missing:
                self._pending_downloads = deque()
                self._in_flight = {}
                self._finish_downloads_phase()
                return
        self._schedule_poll()

    def _handle_file_done(self, file_path, entry):
        try:
            fname = (entry.get("filename") or "").lower()
            if fname.endswith((".elyx", ".eaf")):
                meta = self._parse_elyx_file(str(file_path))
            else:
                content = self._read_plugin_file(str(file_path), max_bytes=8192)
                meta = self._parse_plugin_metadata(content) if content else None
                if not (meta and meta.get("id") and meta.get("version")):
                    full_content = self._read_plugin_file(str(file_path), max_bytes=None)
                    if full_content and full_content != content:
                        meta = self._parse_plugin_metadata(full_content)
            if meta and meta.get("id") and meta.get("version"):
                entry["file_path"] = str(file_path)
                self._record_channel_result(entry, meta["version"], meta.get("name") or meta["id"], meta["id"])
                return
            log(f"Metadata parse failed: @{entry.get('channel_username')} {entry.get('filename')} doc={entry.get('doc_id')} meta={meta}")
        except Exception as e:
            log(f"Error parsing downloaded file {entry.get('filename')}: {e}")
        self._download_failures += 1

    def _parse_elyx_file(self, file_path):
        try:
            import zipfile
            with zipfile.ZipFile(file_path, "r") as zf:
                namelist = zf.namelist()
                names = set(namelist)
                meta_name = None
                for cand in ("metainfo.yml", "metainfo.yaml", "metainfo.json", "meta.yml", "meta.yaml", "meta.json"):
                    if cand in names:
                        meta_name = cand
                        break
                if meta_name is None:
                    for cand in ("refmap.yml", "refmap.yaml", "refmap.json"):
                        if cand in names:
                            try:
                                ref_raw = zf.read(cand).decode("utf-8-sig", errors="replace")
                                if cand.endswith(".json"):
                                    ref = json.loads(ref_raw)
                                    pointed = str(ref.get("metainfo") or ref.get("meta") or "")
                                else:
                                    ref = self._parse_elyx_meta_text(ref_raw)
                                    pointed = str(ref.get("metainfo") or ref.get("meta") or "")
                                pointed = pointed.replace("\\", "/").lstrip("./").strip()
                                if pointed and pointed in names:
                                    meta_name = pointed
                                    break
                            except Exception:
                                pass
                if meta_name is None:
                    meta_cands = [
                        n for n in namelist
                        if n.lower().endswith(("/metainfo.yml", "/metainfo.yaml", "/metainfo.json", "/meta.yml", "/meta.yaml", "/meta.json"))
                    ]
                    if meta_cands:
                        meta_cands.sort(key=lambda s: (s.count("/"), len(s)))
                        meta_name = meta_cands[0]
                if meta_name is None:
                    return None
                meta = self._parse_elyx_meta_raw(
                    zf.read(meta_name).decode("utf-8-sig", errors="replace"), meta_name)
                if meta and meta.get("id") and not meta.get("version"):
                    meta["version"] = "1.0.0"
                return meta
        except Exception as e:
            log(f"Error parsing elyx file {entry_name(file_path)}: {e}")
            return None

    def _parse_elyx_meta_raw(self, raw, name):
        if str(name).lower().endswith(".json"):
            try:
                data = json.loads(raw)
                return {
                    "id": str(data.get("id", "")).strip(),
                    "name": str(data.get("name", "")).strip(),
                    "version": str(data.get("version", "")).strip(),
                }
            except Exception:
                return None
        return self._parse_elyx_meta_text(raw)

    def _parse_elyx_meta_text(self, raw):
        meta = {}
        for line in raw.splitlines():
            m = re.match(r'^[ \t]*([A-Za-z_][A-Za-z0-9_]*)[ \t]*:[ \t]*(.*)$', line)
            if not m:
                continue
            key = m.group(1).lower()
            if key not in ("id", "name", "version", "metainfo"):
                continue
            val = m.group(2).strip()
            q = re.match(r'^(["\'])(.*)\1[ \t]*$', val)
            if q:
                val = q.group(2)
            else:
                val = re.split(r'[ \t]#', val)[0].strip()
            if val and key not in meta:
                meta[key] = val
        return meta

    def _record_channel_result(self, entry, version, name, plugin_id):
        try:
            existing = self._channel_plugins.get(plugin_id)
            if existing is None or self._version_is_newer(str(version), str(existing.get("version", ""))):
                self._channel_plugins[plugin_id] = {
                    "version": str(version),
                    "name": name,
                    "channel_id": entry["channel_id"],
                    "channel_username": entry["channel_username"],
                    "message_id": entry["message_id"],
                    "filename": entry["filename"],
                    "file_path": entry.get("file_path"),
                }
            try:
                channel_cache = self._new_cache_entries.setdefault(entry["channel_username"], {})
                entry_cache = channel_cache.setdefault(entry["filename"], {"docs": {}})
                docs = entry_cache.get("docs")
                if not isinstance(docs, dict):
                    docs = {}
                    entry_cache["docs"] = docs
                docs[str(entry["doc_id"])] = {
                    "plugin_id": plugin_id,
                    "version": str(version),
                    "name": name,
                }
            except Exception:
                pass
        except Exception as e:
            log(f"Error recording channel result: {e}")

    def _finish_downloads_phase(self):
        if self._finalize_triggered:
            return
        missing = [pid for pid in (self._local_plugins or {}) if pid not in (self._channel_plugins or {})]
        if missing and not getattr(self, "_tier2_started", False) and getattr(self, "_tier2_downloads", None):
            self._tier2_started = True
            self._pending_downloads = deque(self._tier2_downloads)
            self._tier2_downloads = deque()
            self._in_flight = {}
            self._total_files_to_download = len(self._pending_downloads)
            self._files_downloaded = 0
            log(f"Starting tier2 download queue: {self._total_files_to_download} files for {len(missing)} missing plugin(s)")
            self._set_progress(self._download_progress_base, self._s("downloading_files", self._total_files_to_download))
            self._schedule_poll()
            return
        self._finalize_triggered = True
        if self._download_failures:
            log(f"Download phase complete with {self._download_failures} failure(s)")
        self._finalize_all_channels()

    def _begin_deep_scan(self, target_channels=None):
        if self._session_changed():
            return
        channels = list(target_channels) if target_channels is not None else list(self._channels_to_check)
        if not channels:
            return
        self._deep_scan_started = True
        self._fetch_mode = "history"
        self._incremental_since = 0
        self._pending_downloads = deque()
        self._in_flight = {}
        self._poll_scheduled = False
        self._finalize_triggered = False
        self._files_downloaded = 0
        self._total_files_to_download = 0
        self._download_failures = 0

        self._set_progress(PROGRESS_DEEP_INTRO, self._s("deep_scan_phase"))
        self._start_channel_queue(channels)

    def _finalize_all_channels(self):
        try:
            self._save_cache()
            updates = []
            up_to_date = []
            not_found = []

            ignored = self._get_ignored_map()
            for pid, local_info in self._local_plugins.items():
                if pid in self._channel_plugins:
                    channel_info = self._channel_plugins[pid]
                    local_ver = local_info["version"]
                    channel_ver = channel_info["version"]
                    if self._version_is_newer(channel_ver, local_ver):
                        if self._is_update_ignored(pid, channel_ver, ignored):
                            continue
                        updates.append({
                            "plugin_id": pid,
                            "name": local_info["name"],
                            "local_version": local_ver,
                            "channel_version": channel_ver,
                            "channel_id": channel_info["channel_id"],
                            "channel_username": channel_info["channel_username"],
                            "message_id": channel_info["message_id"],
                            "file_path": channel_info.get("file_path"),
                        })
                    else:
                        up_to_date.append({
                            "plugin_id": pid,
                            "name": local_info["name"],
                            "version": local_ver,
                            "channel_id": channel_info["channel_id"],
                            "channel_username": channel_info["channel_username"],
                            "message_id": channel_info["message_id"],
                        })
                else:
                    not_found.append({
                        "plugin_id": pid,
                        "name": local_info["name"],
                    })

            self._updates = updates
            self._up_to_date = up_to_date
            self._not_found = not_found

            if not_found and not self._deep_scan_started:
                errored_channels = [
                    ch for ch, st in (self._channel_statuses or {}).items()
                    if (st or {}).get("error")
                ]
                # Only fall back to expensive getHistory deep scan for channels
                # that errored during document search, or when the first pass
                # was incremental (silent check with min_date > 0).
                if errored_channels or self._incremental_since > 0:
                    targets = errored_channels if errored_channels else list(self._channels_to_check)
                    deep_scan_allowed = not self._silent_mode
                    if not deep_scan_allowed:
                        try:
                            last_deep = float(self.get_setting("last_deep_scan_ts", 0) or 0)
                        except Exception:
                            last_deep = 0.0
                        deep_scan_allowed = time.time() - last_deep >= DEEP_SCAN_MIN_INTERVAL_S
                    if deep_scan_allowed and targets:
                        self._begin_deep_scan(targets)
                        return

            if self._deep_scan_started:
                try:
                    self.set_setting("last_deep_scan_ts", time.time())
                except Exception:
                    pass
            self._set_progress(PROGRESS_FINALIZE, self._s("comparing_versions"))
            self._store_last_results()
            if updates:
                self._banner_dismissed = False
            run_on_ui_thread(self._inject_icon_now)
            self._last_scan_exists = True

            if getattr(self, "_app_in_background", False) and bool(self.get_setting("scan_in_background", True)):
                self._pending_results_on_resume = True
                self._pending_results_silent = bool(self._silent_mode)
                run_on_ui_thread(self._dismiss_loading_dialog)
            elif self._silent_mode:
                if updates:
                    run_on_ui_thread(self._show_updates_bulletin)
            else:
                self._set_progress(100, self._s("done"))
                run_on_ui_thread(self._dismiss_loading_dialog)
                run_on_ui_thread(self._show_results_dialog)
                if updates:
                    run_on_ui_thread(self._show_updates_bulletin)

            try:
                self.set_setting("last_check_ts", time.time())
                all_channels_ok = all(not (st or {}).get("error") for st in (self._channel_statuses or {}).values())
                if self._incremental_since == 0 and all_channels_ok:
                    self.set_setting("last_full_scan_ts", time.time())
            except Exception:
                pass
            self._end_check()

        except Exception as e:
            log(f"Error finalizing check: {e}\n{traceback.format_exc()}")
            if not self._silent_mode:
                run_on_ui_thread(self._dismiss_loading_dialog)
                run_on_ui_thread(lambda: BulletinHelper.show_error(self._s("error_comparing")))
            self._end_check()

    def _get_local_plugins(self):
        plugins = {}
        plugins_dir = get_plugins_dir()
        if not plugins_dir or not os.path.isdir(str(plugins_dir)):
            return plugins

        dir_path = str(plugins_dir)
        sources = []
        try:
            for entry in os.listdir(dir_path):
                full = os.path.join(dir_path, entry)
                if not os.path.isfile(full):
                    continue
                if entry.startswith(".") or entry.startswith("_"):
                    continue
                lower = entry.lower()
                if lower.endswith((".plugin", ".py")):
                    sources.append((full, "py"))
                elif lower.endswith((".elyx", ".eaf")):
                    sources.append((full, "elyx"))
        except Exception as e:
            log(f"Error listing plugins_dir: {e}")

        for file_path, kind in sources:
            try:
                meta = None
                if kind == "py":
                    content = self._read_plugin_file(file_path, max_bytes=8192)
                    meta = self._parse_plugin_metadata(content) if content else None
                    if not (meta and meta.get("id")):
                        full_content = self._read_plugin_file(file_path, max_bytes=None)
                        if full_content and full_content != content:
                            meta = self._parse_plugin_metadata(full_content)
                elif kind == "elyx":
                    meta = self._parse_elyx_file(file_path)
                if meta and meta.get("id"):
                    pid = meta["id"]
                    info = {
                        "name": meta.get("name", pid),
                        "version": meta.get("version", "0"),
                        "path": str(file_path),
                    }
                    existing = plugins.get(pid)
                    if existing is None:
                        plugins[pid] = info
                    else:
                        base = os.path.basename(file_path)
                        if base.endswith(".plugin") or self._version_is_newer(str(info["version"]), str(existing.get("version", ""))):
                            plugins[pid] = info
            except Exception:
                pass

        # Also include all plugins known to PluginsController (both enabled
        # and disabled) so disabled plugins are never missed regardless of
        # file name or location.
        try:
            if jclass is not None:
                PluginsController = jclass("com.exteragram.messenger.plugins.PluginsController")
                ctrl = PluginsController.getInstance()
                if ctrl is not None:
                    ctrl_plugins = ctrl.getPlugins()
                    if ctrl_plugins is not None:
                        it = ctrl_plugins.values().iterator()
                        while it.hasNext():
                            p = it.next()
                            if p is None:
                                continue
                            pid = str(p.getId() or "").strip()
                            if not pid:
                                continue
                            name = str(p.getName() or pid)
                            ver = str(p.getVersion() or "0")
                            path = ""
                            try:
                                path = str(ctrl.getPluginPath(pid) or "")
                            except Exception:
                                path = ""
                            existing = plugins.get(pid)
                            if existing is None:
                                plugins[pid] = {
                                    "name": name,
                                    "version": ver,
                                    "path": path,
                                }
                            else:
                                if (not existing.get("path")) and path:
                                    existing["path"] = path
                                if self._version_is_newer(ver, str(existing.get("version", ""))):
                                    existing["version"] = ver
                                    existing["name"] = name
        except Exception as e:
            log(f"Error reading PluginsController plugins: {e}")
        return plugins

    def _parse_plugin_metadata(self, source):
        meta = {}

        m = re.search(r'''__id__\s*=\s*(?:"|')([^"']+)(?:"|')''', source)
        if m:
            meta["id"] = m.group(1)
        m = re.search(r'''__name__\s*=\s*(?:"|')([^"']+)(?:"|')''', source)
        if m:
            meta["name"] = m.group(1)
        m = re.search(r'''__version__\s*=\s*(?:"|')([^"']+)(?:"|')''', source)
        if m:
            meta["version"] = m.group(1)

        if not meta.get("id"):
            try:
                tree = ast.parse(source)
                for node in ast.iter_child_nodes(tree):
                    if isinstance(node, ast.Assign):
                        for target in node.targets:
                            if isinstance(target, ast.Name) and self._get_ast_value(node.value):
                                val = self._get_ast_value(node.value)
                                if target.id == "__id__" and not meta.get("id"):
                                    meta["id"] = val
                                elif target.id == "__name__" and not meta.get("name"):
                                    meta["name"] = val
                                elif target.id == "__version__" and not meta.get("version"):
                                    meta["version"] = val
            except Exception:
                pass

        return meta

    def _get_ast_value(self, node):
        if isinstance(node, ast.Constant):
            return str(node.value)
        return None

    def _read_plugin_file(self, file_path, max_bytes=8192):
        for enc in ["utf-8", "latin-1"]:
            try:
                with open(file_path, "r", encoding=enc, errors="replace") as f:
                    return f.read(max_bytes) if max_bytes else f.read()
            except Exception:
                continue
        return None

    def _version_token(self, token):
        m = re.search(r"\d+", token)
        return int(m.group()) if m else None

    def _version_is_newer(self, new_ver, old_ver):
        try:
            new_tokens = [t for t in re.split(r"[._\-+]", str(new_ver)) if t]
            old_tokens = [t for t in re.split(r"[._\-+]", str(old_ver)) if t]
            new_parts = [p for p in (self._version_token(t) for t in new_tokens) if p is not None]
            old_parts = [p for p in (self._version_token(t) for t in old_tokens) if p is not None]
            if not new_parts or not old_parts:
                return str(new_ver) != str(old_ver)
            max_len = max(len(new_parts), len(old_parts))
            while len(new_parts) < max_len:
                new_parts.append(0)
            while len(old_parts) < max_len:
                old_parts.append(0)
            return new_parts > old_parts
        except (ValueError, AttributeError):
            return str(new_ver) != str(old_ver)

    def _get_document_filename(self, doc):
        if not hasattr(doc, "attributes") or not doc.attributes:
            return None
        for j in range(doc.attributes.size()):
            attr = doc.attributes.get(j)
            if isinstance(attr, TLRPC.TL_documentAttributeFilename):
                return attr.file_name
        return None

    def _load_cache(self):
        try:
            if get_cache_dir is None:
                return {"channels": {}}
            cache_dir = get_cache_dir()
            if cache_dir is None:
                return {"channels": {}}
            path = os.path.join(str(cache_dir), CACHE_FILE_NAME)
            if not os.path.isfile(path):
                return {"channels": {}}
            with open(path, "r", encoding="utf-8") as f:
                raw = f.read()
            if not raw:
                return {"channels": {}}
            data = json.loads(raw)
            if data.get("version") not in (1, CACHE_VERSION):
                return {"channels": {}}
            if not isinstance(data.get("channels"), dict):
                data["channels"] = {}
            migrated = {}
            for username, files in data["channels"].items():
                if not isinstance(files, dict):
                    continue
                new_files = {}
                for fname, val in files.items():
                    if isinstance(val, dict) and "docs" not in val and val.get("doc_id") is not None:
                        new_files[fname] = {"docs": {str(val.get("doc_id")): {
                            "plugin_id": val.get("plugin_id"),
                            "version": val.get("version"),
                            "name": val.get("name"),
                        }}}
                    else:
                        new_files[fname] = val
                migrated[username] = new_files
            data["channels"] = migrated
            return data
        except Exception:
            return {"channels": {}}

    def _save_cache(self):
        try:
            if get_cache_dir is None:
                return
            cache_dir = get_cache_dir()
            if cache_dir is None:
                return
            cache_dir_path = str(cache_dir)
            try:
                os.makedirs(cache_dir_path, exist_ok=True)
            except Exception:
                pass
            channels = dict(self._cache_data.get("channels", {}))
            for username, entries in self._new_cache_entries.items():
                merged = dict(channels.get(username, {}))
                for fname, entry_cache in entries.items():
                    existing = merged.get(fname)
                    if (isinstance(existing, dict) and isinstance(existing.get("docs"), dict)
                            and isinstance(entry_cache, dict) and isinstance(entry_cache.get("docs"), dict)):
                        combined = dict(existing["docs"])
                        combined.update(entry_cache["docs"])
                        merged[fname] = {"docs": combined}
                    else:
                        merged[fname] = entry_cache
                channels[username] = merged
            payload = {
                "version": CACHE_VERSION,
                "channels": channels,
            }
            with open(os.path.join(cache_dir_path, CACHE_FILE_NAME), "w", encoding="utf-8") as f:
                f.write(json.dumps(payload))
        except Exception:
            pass

    def _get_channels_to_check(self):
        channels = []
        custom = self._get_saved_custom_channels_text()
        if custom:
            normalized = custom.replace("\r", " ").replace("\n", " ")
            for part in re.split(r"[\s,;]+", normalized):
                line = part.strip()
                if not line:
                    continue
                username = self._extract_username_from_url(line)
                if username and username not in channels:
                    channels.append(username)
        return channels

    def _extract_username_from_url(self, text):
        if text.startswith("@"):
            text = text[1:]

        patterns = [
            r'(?:https?://)?(?:t\.me|telegram\.me|telegram\.dog)/([a-zA-Z0-9_]+)',
            r'(?:https?://)?([a-zA-Z0-9_]+)\.(?:t\.me|telegram\.me|telegram\.dog)',
        ]
        for pattern in patterns:
            m = re.search(pattern, text)
            if m:
                return m.group(1)

        if "@" in text:
            text = text.split("@")[-1]

        return text

    def _error_text(self, error, fallback):
        try:
            text = getattr(error, "text", None)
            if text:
                return str(text)
        except Exception:
            pass
        try:
            s = str(error)
            if s and s != "None":
                return s
        except Exception:
            pass
        return fallback

    def _show_loading_dialog(self):
        try:
            fragment = get_last_fragment()
            if not fragment:
                return
            activity = fragment.getParentActivity()
            if not activity:
                return

            def show():
                try:
                    from android.widget import LinearLayout, TextView
                    from android.view import Gravity, View as AndroidView

                    self._dismiss_loading_dialog()
                    pal = _M3Palette.resolve(activity)
                    bold_tf = _m3_bold()
                    dlg, card = _m3_create_dialog(activity, pal, cancelable=True)

                    hdr = LinearLayout(activity)
                    hdr.setOrientation(LinearLayout.HORIZONTAL)
                    hdr.setGravity(Gravity.CENTER_VERTICAL)

                    title_tv = TextView(activity)
                    title_tv.setText(self._s("checking_title"))
                    title_tv.setTextSize(19.0)
                    title_tv.setTextColor(pal.onSurface)
                    if bold_tf is not None:
                        title_tv.setTypeface(bold_tf)
                    hdr.addView(title_tv, LinearLayout.LayoutParams(0, -2, 1.0))

                    pct = max(0, min(100, int(getattr(self, "_progress", 0) or 0)))
                    pct_tv = TextView(activity)
                    pct_tv.setText(f"{pct}%")
                    pct_tv.setTextSize(12.5)
                    pct_tv.setTextColor(pal.onPrimaryContainer)
                    if bold_tf is not None:
                        pct_tv.setTypeface(bold_tf)
                    pct_tv.setBackground(_m3_shape(pal.primaryContainer, 999, 999, 0))
                    pct_tv.setPadding(_m3_dp(10), _m3_dp(4), _m3_dp(10), _m3_dp(4))
                    hdr.addView(pct_tv)

                    h_lp = LinearLayout.LayoutParams(-1, -2)
                    h_lp.bottomMargin = _m3_dp(12)
                    card.addView(hdr, h_lp)

                    msg = getattr(self, "_last_progress_message", None) or self._s("reading_plugins")
                    msg_tv = TextView(activity)
                    msg_tv.setText(str(msg))
                    msg_tv.setTextSize(14.0)
                    msg_tv.setTextColor(pal.onSurfaceVariant)
                    m_lp = LinearLayout.LayoutParams(-1, -2)
                    m_lp.bottomMargin = _m3_dp(14)
                    card.addView(msg_tv, m_lp)

                    track = LinearLayout(activity)
                    track.setOrientation(LinearLayout.HORIZONTAL)
                    track.setBackground(_m3_shape(pal.surfaceContainerHighest, 999, 999, 0))
                    track_h = _m3_dp(7)

                    bar_fill = AndroidView(activity)
                    bar_fill.setBackground(_m3_shape(pal.primary, 999, 999, 0))
                    bar_rest = AndroidView(activity)

                    fill_w = max(4.0, float(pct)) if pct > 0 else 4.0
                    rest_w = max(0.0, 100.0 - fill_w)
                    track.addView(bar_fill, LinearLayout.LayoutParams(0, track_h, fill_w))
                    track.addView(bar_rest, LinearLayout.LayoutParams(0, track_h, rest_w))

                    t_lp = LinearLayout.LayoutParams(-1, track_h)
                    t_lp.bottomMargin = _m3_dp(20)
                    card.addView(track, t_lp)

                    btn_row = LinearLayout(activity)
                    btn_row.setOrientation(LinearLayout.HORIZONTAL)

                    min_btn = _m3_pill_button(
                        activity,
                        self._s("minimize"),
                        pal.secondaryContainer,
                        pal.onSecondaryContainer,
                        pal.rippleOnSurface,
                        on_click=lambda v: self._minimize_check(dlg),
                    )
                    min_lp = LinearLayout.LayoutParams(0, -2, 1.0)
                    min_lp.rightMargin = _m3_dp(8)
                    btn_row.addView(min_btn, min_lp)

                    cancel_btn = _m3_pill_button(
                        activity,
                        self._s("cancel"),
                        pal.errorBg,
                        pal.errorFg,
                        pal.rippleOnError,
                        on_click=lambda v: self._cancel_check(dlg),
                    )
                    btn_row.addView(cancel_btn, LinearLayout.LayoutParams(0, -2, 1.0))

                    card.addView(btn_row, LinearLayout.LayoutParams(-1, -2))

                    self._loading_dialog = dlg
                    self._loading_builder = None
                    self._loading_views = {
                        "msg_tv": msg_tv,
                        "pct_tv": pct_tv,
                        "bar_fill": bar_fill,
                        "bar_rest": bar_rest,
                    }
                    dlg.show()
                except Exception as e:
                    log(f"Error showing loading dialog: {e}")

            run_on_ui_thread(show)
        except Exception as e:
            log(f"Error in _show_loading_dialog: {e}")

    def _minimize_check(self, dialog):
        try:
            dialog.dismiss()
        except Exception:
            pass
        self._loading_dialog = None
        self._loading_builder = None
        self._loading_views = None
        BulletinHelper.show_info(self._s("minimized_info"))

    def _cancel_check(self, dialog):
        try:
            dialog.dismiss()
        except Exception:
            pass
        self._loading_dialog = None
        self._loading_builder = None
        self._loading_views = None
        self._end_check()
        BulletinHelper.show_info(self._s("check_cancelled"))

    def _dismiss_loading_dialog(self):
        try:
            if self._loading_dialog:
                self._loading_dialog.dismiss()
            self._loading_dialog = None
            self._loading_builder = None
            self._loading_views = None
        except Exception:
            pass

    def _set_progress(self, percent, message, force=False):
        if self._silent_mode:
            return
        try:
            percent = min(int(percent), 100)
            msg_changed = getattr(self, "_last_progress_message", None) != message
            if not force and percent <= self._progress and not msg_changed:
                return
            now = time.time() * 1000.0
            if not force and not msg_changed and percent < 100:
                if self._progress_ts and now - self._progress_ts < PROGRESS_THROTTLE_MS:
                    return
            self._progress_ts = now
            self._progress = percent
            self._last_progress_message = message

            def update():
                try:
                    views = getattr(self, "_loading_views", None)
                    if views:
                        pct = max(0, min(100, int(self._progress)))
                        try:
                            views["pct_tv"].setText(f"{pct}%")
                        except Exception:
                            pass
                        try:
                            views["msg_tv"].setText(str(message))
                        except Exception:
                            pass
                        try:
                            fill_w = max(4.0, float(pct)) if pct > 0 else 4.0
                            rest_w = max(0.0, 100.0 - fill_w)
                            lp_f = views["bar_fill"].getLayoutParams()
                            lp_r = views["bar_rest"].getLayoutParams()
                            lp_f.weight = fill_w
                            lp_r.weight = rest_w
                            views["bar_fill"].setLayoutParams(lp_f)
                            views["bar_rest"].setLayoutParams(lp_r)
                        except Exception:
                            pass
                        return
                    dlg = self._loading_dialog
                    if dlg:
                        try:
                            if hasattr(dlg, "set_progress"):
                                dlg.set_progress(self._progress)
                            elif hasattr(dlg, "setProgress"):
                                dlg.setProgress(self._progress)
                        except Exception:
                            pass
                        try:
                            if hasattr(dlg, "set_message"):
                                dlg.set_message(message)
                            elif hasattr(dlg, "setMessage"):
                                dlg.setMessage(message)
                        except Exception:
                            pass
                except Exception:
                    pass

            run_on_ui_thread(update)
        except Exception:
            pass

    def _get_ignored_map(self):
        try:
            raw = self.get_setting("ignored_updates_json", "")
            if raw:
                data = json.loads(raw)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
        return {}

    def _save_ignored_map(self, ignored):
        try:
            self.set_setting("ignored_updates_json", json.dumps(ignored), reload_settings=True)
        except Exception:
            try:
                self.set_setting("ignored_updates_json", json.dumps(ignored))
            except Exception:
                pass

    def _is_update_ignored(self, pid, version, ignored=None):
        if ignored is None:
            ignored = self._get_ignored_map()
        entry = ignored.get(pid)
        if not isinstance(entry, dict):
            return False
        if entry.get("all"):
            return True
        versions = entry.get("versions")
        return isinstance(versions, list) and str(version) in [str(v) for v in versions]

    def _on_ignore_update(self, entry):
        try:
            fragment = get_last_fragment()
            if not fragment:
                return
            activity = fragment.getParentActivity()
            if not activity:
                return
            from android.widget import LinearLayout, TextView

            pal = _M3Palette.resolve(activity)
            bold_tf = _m3_bold()
            dlg, card = _m3_create_dialog(activity, pal, cancelable=True)

            title_tv = TextView(activity)
            title_tv.setText(str(entry.get("name") or entry.get("plugin_id") or self._s("ignore_this_version")))
            title_tv.setTextSize(19.0)
            title_tv.setTextColor(pal.onSurface)
            if bold_tf is not None:
                title_tv.setTypeface(bold_tf)
            card.addView(title_tv)

            msg_tv = TextView(activity)
            msg_tv.setText(self._s("ignore_question"))
            msg_tv.setTextSize(14.0)
            msg_tv.setTextColor(pal.onSurfaceVariant)
            msg_tv.setPadding(0, _m3_dp(6), 0, _m3_dp(18))
            card.addView(msg_tv)

            b1 = _m3_pill_button(
                activity,
                self._s("ignore_this_version"),
                pal.primary,
                pal.onPrimary,
                pal.rippleOnPrimary,
                on_click=lambda v: self._apply_ignore(entry, False, dlg),
            )
            b1_lp = LinearLayout.LayoutParams(-1, -2)
            b1_lp.bottomMargin = _m3_dp(8)
            card.addView(b1, b1_lp)

            b2 = _m3_pill_button(
                activity,
                self._s("ignore_all_versions"),
                pal.errorBg,
                pal.errorFg,
                pal.rippleOnError,
                on_click=lambda v: self._apply_ignore(entry, True, dlg),
            )
            b2_lp = LinearLayout.LayoutParams(-1, -2)
            b2_lp.bottomMargin = _m3_dp(8)
            card.addView(b2, b2_lp)

            b3 = _m3_pill_button(
                activity,
                self._s("cancel"),
                pal.surfaceContainerHighest,
                pal.onSurface,
                pal.rippleOnSurface,
                on_click=lambda v: dlg.dismiss(),
            )
            card.addView(b3, LinearLayout.LayoutParams(-1, -2))

            dlg.show()
        except Exception as e:
            log(f"Error showing ignore dialog: {e}")

    def _dismiss_results_dialog(self):
        try:
            dlg = self._results_dialog_holder.get("dialog")
            if dlg is not None:
                dlg.dismiss()
        except Exception:
            pass
        self._results_dialog_holder["dialog"] = None

    def _ignore_plugin(self, pid, version=None, all_versions=False):
        if not pid:
            return
        ignored = self._get_ignored_map()
        slot = ignored.get(pid)
        if not isinstance(slot, dict):
            slot = {}
            ignored[pid] = slot
        if all_versions or not version:
            slot["all"] = True
        else:
            versions = slot.get("versions")
            if not isinstance(versions, list):
                versions = []
                slot["versions"] = versions
            if str(version) not in [str(v) for v in versions]:
                versions.append(str(version))
        self._save_ignored_map(ignored)

    def _apply_ignore(self, entry, all_versions, confirm_dialog=None):
        try:
            if confirm_dialog is not None:
                try:
                    confirm_dialog.dismiss()
                except Exception:
                    pass
            self._dismiss_results_dialog()
            pid = entry.get("plugin_id")
            self._ignore_plugin(pid, entry.get("channel_version"), all_versions)
            self._updates = [
                u for u in self._updates
                if not (u.get("plugin_id") == pid and (all_versions or u.get("channel_version") == entry.get("channel_version")))
            ]
            self._store_last_results()
            BulletinHelper.show_info(self._s("ignored_bulletin"))
            run_on_ui_thread(self._inject_icon_now)
            run_on_ui_thread(self._show_results_dialog)
        except Exception as e:
            log(f"Error applying ignore: {e}")

    def _ignored_summary(self):
        try:
            count = len(self._get_ignored_map())
            if count:
                return self._s("ignored_summary", count)
        except Exception:
            pass
        return self._s("ignored_none")

    def _on_manage_ignored(self, view=None):
        try:
            fragment = get_last_fragment()
            if not fragment:
                return
            activity = fragment.getParentActivity()
            if not activity:
                return
            self._build_ignored_manager(activity)
        except Exception as e:
            log(f"Error opening ignored manager: {e}")

    def _ignored_scope_text(self, pid, slot):
        try:
            if slot.get("all"):
                return self._s("ignored_all_label")
            versions = slot.get("versions")
            if isinstance(versions, list) and versions:
                return self._s("ignored_versions_label", ", ".join(str(v) for v in versions))
        except Exception:
            pass
        return ""

    def _build_ignored_manager(self, activity, dialog_holder=None):
        try:
            from android.widget import LinearLayout, ScrollView, TextView
            from android.view import Gravity

            if dialog_holder is None:
                dialog_holder = self._results_dialog_holder

            pal = _M3Palette.resolve(activity)
            bold_tf = _m3_bold()
            sheet, root = _m3_create_sheet(activity, pal, focusable=False)

            title_tv = TextView(activity)
            title_tv.setText(self._s("ignored_title"))
            title_tv.setTextSize(22.0)
            title_tv.setTextColor(pal.onSurface)
            if bold_tf is not None:
                title_tv.setTypeface(bold_tf)
            title_tv.setPadding(0, 0, 0, _m3_dp(12))
            root.addView(title_tv)

            scr = ScrollView(activity)
            scr.setVerticalScrollBarEnabled(False)
            list_layout = LinearLayout(activity)
            list_layout.setOrientation(LinearLayout.VERTICAL)
            scr.addView(list_layout)

            ignored = self._get_ignored_map()
            items = [(pid, slot) for pid, slot in sorted(ignored.items()) if isinstance(slot, dict)]

            max_h = _m3_dp(340)
            try:
                dm = activity.getResources().getDisplayMetrics()
                max_h = int(dm.heightPixels * 0.48)
            except Exception:
                pass
            scr_lp = LinearLayout.LayoutParams(-1, max_h if len(items) > 5 else -2)
            scr_lp.bottomMargin = _m3_dp(14)
            root.addView(scr, scr_lp)

            if not items:
                empty_card = LinearLayout(activity)
                empty_card.setOrientation(LinearLayout.VERTICAL)
                empty_card.setBackground(_m3_shape(pal.surfaceContainer, 20, 20, pal.outlineVariant))
                empty_card.setPadding(_m3_dp(18), _m3_dp(18), _m3_dp(18), _m3_dp(18))
                empty = TextView(activity)
                empty.setText(self._s("ignored_empty_list"))
                empty.setTextSize(14.0)
                empty.setTextColor(pal.onSurfaceVariant)
                empty.setGravity(Gravity.CENTER)
                empty_card.addView(empty)
                list_layout.addView(empty_card)

            total = len(items)
            for idx, (pid, slot) in enumerate(items):
                top_r = 20 if idx == 0 else 6
                bot_r = 20 if idx == total - 1 else 6

                row = LinearLayout(activity)
                row.setOrientation(LinearLayout.HORIZONTAL)
                row.setGravity(Gravity.CENTER_VERTICAL)
                row.setBackground(_m3_shape(pal.surfaceContainer, top_r, bot_r, 0))
                row.setPadding(_m3_dp(16), _m3_dp(12), _m3_dp(12), _m3_dp(12))

                left = LinearLayout(activity)
                left.setOrientation(LinearLayout.VERTICAL)
                pid_view = TextView(activity)
                pid_view.setText(str(pid))
                pid_view.setTextSize(15.0)
                pid_view.setTextColor(pal.onSurface)
                if bold_tf is not None:
                    pid_view.setTypeface(bold_tf)
                left.addView(pid_view)

                scope = self._ignored_scope_text(pid, slot)
                if scope:
                    scope_view = TextView(activity)
                    scope_view.setText(scope)
                    scope_view.setTextSize(12.0)
                    scope_view.setTextColor(pal.onSecondaryContainer)
                    scope_view.setBackground(_m3_shape(pal.secondaryContainer, 999, 999, 0))
                    scope_view.setPadding(_m3_dp(10), _m3_dp(3), _m3_dp(10), _m3_dp(3))
                    s_lp = LinearLayout.LayoutParams(-2, -2)
                    s_lp.topMargin = _m3_dp(5)
                    left.addView(scope_view, s_lp)

                row.addView(left, LinearLayout.LayoutParams(0, -2, 1.0))

                remove = TextView(activity)
                remove.setText("\u2715")
                remove.setTextSize(13.5)
                remove.setTextColor(pal.errorFg)
                if bold_tf is not None:
                    remove.setTypeface(bold_tf)
                remove.setGravity(Gravity.CENTER)
                remove.setBackground(_m3_ripple(pal.errorBg, pal.rippleOnError, 999, 999, 0))
                remove.setClickable(True)
                remove.setFocusable(True)

                def _on_rm(v, p=pid):
                    _m3_haptic(v)
                    self._remove_ignored(p)

                remove.setOnClickListener(OnClickListener(_on_rm))
                rm_lp = LinearLayout.LayoutParams(_m3_dp(34), _m3_dp(34))
                rm_lp.leftMargin = _m3_dp(10)
                row.addView(remove, rm_lp)

                r_lp = LinearLayout.LayoutParams(-1, -2)
                if idx < total - 1:
                    r_lp.bottomMargin = _m3_dp(3)
                list_layout.addView(row, r_lp)

            btn_row = LinearLayout(activity)
            btn_row.setOrientation(LinearLayout.HORIZONTAL)

            close_btn = _m3_pill_button(
                activity,
                self._s("close"),
                pal.surfaceContainerHigh,
                pal.onSurface,
                pal.rippleOnSurface,
                on_click=lambda v: sheet.dismiss(),
            )
            c_lp = LinearLayout.LayoutParams(0, -2, 1.0)
            c_lp.rightMargin = _m3_dp(8)
            btn_row.addView(close_btn, c_lp)

            add_btn = _m3_pill_button(
                activity,
                "+ " + self._s("ignored_add"),
                pal.primary,
                pal.onPrimary,
                pal.rippleOnPrimary,
                on_click=lambda v: self._on_add_ignored(),
            )
            btn_row.addView(add_btn, LinearLayout.LayoutParams(0, -2, 1.3))

            root.addView(btn_row, LinearLayout.LayoutParams(-1, -2))

            sheet.setCustomView(root)
            sheet.show()
            dialog_holder["dialog"] = sheet
            return sheet
        except Exception as e:
            log(f"Error building ignored manager: {e}\n{traceback.format_exc()}")
            return None

    def _remove_ignored(self, pid):
        try:
            ignored = self._get_ignored_map()
            if pid in ignored:
                del ignored[pid]
                self._save_ignored_map(ignored)
            self._dismiss_results_dialog()
            self._on_manage_ignored()
        except Exception as e:
            log(f"Error removing ignored plugin: {e}")

    def _on_add_ignored(self):
        try:
            self._dismiss_results_dialog()
            fragment = get_last_fragment()
            if not fragment:
                return
            activity = fragment.getParentActivity()
            if not activity:
                return

            local = self._get_local_plugins()
            if not local:
                BulletinHelper.show_info(self._s("ignored_no_plugins"))
                return

            from android.widget import LinearLayout, ScrollView, TextView
            from android.view import Gravity

            pal = _M3Palette.resolve(activity)
            bold_tf = _m3_bold()
            sheet, root = _m3_create_sheet(activity, pal, focusable=False)

            title_tv = TextView(activity)
            title_tv.setText(self._s("ignored_pick_title"))
            title_tv.setTextSize(22.0)
            title_tv.setTextColor(pal.onSurface)
            if bold_tf is not None:
                title_tv.setTypeface(bold_tf)
            root.addView(title_tv)

            hint = TextView(activity)
            hint.setText(self._s("ignored_pick_hint"))
            hint.setTextSize(13.5)
            hint.setTextColor(pal.onSurfaceVariant)
            hint.setPadding(0, _m3_dp(4), 0, _m3_dp(12))
            root.addView(hint)

            sorted_pids = sorted(local.keys(), key=lambda p: str(local[p].get("name") or p).lower())

            scr = ScrollView(activity)
            scr.setVerticalScrollBarEnabled(False)
            lay = LinearLayout(activity)
            lay.setOrientation(LinearLayout.VERTICAL)
            scr.addView(lay)

            max_h = _m3_dp(360)
            try:
                dm = activity.getResources().getDisplayMetrics()
                max_h = int(dm.heightPixels * 0.50)
            except Exception:
                pass
            scr_lp = LinearLayout.LayoutParams(-1, max_h if len(sorted_pids) > 6 else -2)
            scr_lp.bottomMargin = _m3_dp(14)
            root.addView(scr, scr_lp)

            total = len(sorted_pids)
            for idx, pid in enumerate(sorted_pids):
                info = local[pid]
                top_r = 20 if idx == 0 else 6
                bot_r = 20 if idx == total - 1 else 6

                row = LinearLayout(activity)
                row.setOrientation(LinearLayout.HORIZONTAL)
                row.setGravity(Gravity.CENTER_VERTICAL)
                row.setBackground(_m3_ripple(pal.surfaceContainer, pal.rippleOnSurface, top_r, bot_r, 0))
                row.setPadding(_m3_dp(16), _m3_dp(12), _m3_dp(16), _m3_dp(12))
                row.setClickable(True)
                row.setFocusable(True)

                left = LinearLayout(activity)
                left.setOrientation(LinearLayout.VERTICAL)

                name_view = TextView(activity)
                name_view.setText(str(info.get("name") or pid))
                name_view.setTextSize(15.0)
                name_view.setTextColor(pal.onSurface)
                if bold_tf is not None:
                    name_view.setTypeface(bold_tf)
                left.addView(name_view)

                sub_view = TextView(activity)
                sub_view.setText(str(pid))
                sub_view.setTextSize(12.5)
                sub_view.setTextColor(pal.onSurfaceVariant)
                left.addView(sub_view)

                row.addView(left, LinearLayout.LayoutParams(0, -2, 1.0))

                ver_str = str(info.get("version", ""))
                if ver_str:
                    ver_pill = TextView(activity)
                    ver_pill.setText("v" + ver_str)
                    ver_pill.setTextSize(12.0)
                    ver_pill.setTextColor(pal.onSecondaryContainer)
                    if bold_tf is not None:
                        ver_pill.setTypeface(bold_tf)
                    ver_pill.setBackground(_m3_shape(pal.secondaryContainer, 999, 999, 0))
                    ver_pill.setPadding(_m3_dp(10), _m3_dp(4), _m3_dp(10), _m3_dp(4))
                    vp_lp = LinearLayout.LayoutParams(-2, -2)
                    vp_lp.leftMargin = _m3_dp(8)
                    row.addView(ver_pill, vp_lp)

                entry_obj = {
                    "plugin_id": pid,
                    "name": info.get("name") or pid,
                    "channel_version": info.get("version"),
                }

                def _on_pick(v, e=entry_obj):
                    _m3_haptic(v)
                    self._on_ignore_installed(e)

                row.setOnClickListener(OnClickListener(_on_pick))

                r_lp = LinearLayout.LayoutParams(-1, -2)
                if idx < total - 1:
                    r_lp.bottomMargin = _m3_dp(3)
                lay.addView(row, r_lp)

            cancel_btn = _m3_pill_button(
                activity,
                self._s("cancel"),
                pal.surfaceContainerHigh,
                pal.onSurface,
                pal.rippleOnSurface,
                on_click=lambda v: sheet.dismiss(),
            )
            root.addView(cancel_btn, LinearLayout.LayoutParams(-1, -2))

            sheet.setCustomView(root)
            sheet.show()
            self._results_dialog_holder["dialog"] = sheet
        except Exception as e:
            log(f"Error showing ignored picker: {e}")

    def _on_ignore_installed(self, entry):
        try:
            fragment = get_last_fragment()
            if not fragment:
                return
            activity = fragment.getParentActivity()
            if not activity:
                return
            from android.widget import LinearLayout, TextView

            pal = _M3Palette.resolve(activity)
            bold_tf = _m3_bold()
            dlg, card = _m3_create_dialog(activity, pal, cancelable=True)

            title_tv = TextView(activity)
            title_tv.setText(str(entry.get("name") or entry.get("plugin_id") or ""))
            title_tv.setTextSize(19.0)
            title_tv.setTextColor(pal.onSurface)
            if bold_tf is not None:
                title_tv.setTypeface(bold_tf)
            card.addView(title_tv)

            msg_tv = TextView(activity)
            msg_tv.setText(self._s("ignore_question"))
            msg_tv.setTextSize(14.0)
            msg_tv.setTextColor(pal.onSurfaceVariant)
            msg_tv.setPadding(0, _m3_dp(6), 0, _m3_dp(18))
            card.addView(msg_tv)

            b1 = _m3_pill_button(
                activity,
                self._s("ignore_this_version"),
                pal.primary,
                pal.onPrimary,
                pal.rippleOnPrimary,
                on_click=lambda v: self._apply_ignore_installed(entry, False, dlg),
            )
            b1_lp = LinearLayout.LayoutParams(-1, -2)
            b1_lp.bottomMargin = _m3_dp(8)
            card.addView(b1, b1_lp)

            b2 = _m3_pill_button(
                activity,
                self._s("ignore_all_versions"),
                pal.errorBg,
                pal.errorFg,
                pal.rippleOnError,
                on_click=lambda v: self._apply_ignore_installed(entry, True, dlg),
            )
            b2_lp = LinearLayout.LayoutParams(-1, -2)
            b2_lp.bottomMargin = _m3_dp(8)
            card.addView(b2, b2_lp)

            b3 = _m3_pill_button(
                activity,
                self._s("cancel"),
                pal.surfaceContainerHighest,
                pal.onSurface,
                pal.rippleOnSurface,
                on_click=lambda v: dlg.dismiss(),
            )
            card.addView(b3, LinearLayout.LayoutParams(-1, -2))

            dlg.show()
        except Exception as e:
            log(f"Error showing installed ignore dialog: {e}")

    def _apply_ignore_installed(self, entry, all_versions, confirm_dialog=None):
        try:
            if confirm_dialog is not None:
                try:
                    confirm_dialog.dismiss()
                except Exception:
                    pass
            self._ignore_plugin(entry.get("plugin_id"), entry.get("channel_version"), all_versions)
            BulletinHelper.show_info(self._s("ignored_saved"))
            self._on_manage_ignored()
        except Exception as e:
            log(f"Error applying installed ignore: {e}")

    def _theme_color(self, key_name, fallback):
        try:
            if Theme is not None:
                key = getattr(Theme, key_name, None)
                if key is not None:
                    return Theme.getColor(key)
        except Exception:
            pass
        return fallback

    def _show_updates_bulletin(self):
        try:
            count = len(getattr(self, "_updates", []) or [])
            if count <= 0:
                return
            msg = self._s("updates_bulletin_msg", self._plural_updates(count, with_plugin=True))
            btn_text = self._s("updates_bulletin_btn")
            icon_res = 0
            try:
                from org.telegram.messenger import R
                icon_res = getattr(R.raw, "ic_download", getattr(R.raw, "info", 0))
            except Exception:
                icon_res = 0
            try:
                BulletinHelper.show_with_button(
                    msg,
                    icon_res,
                    btn_text,
                    lambda: self._show_results_dialog(),
                    duration=7000,
                )
                return
            except Exception:
                pass
            try:
                from org.telegram.ui.Components import BulletinFactory
                frag = get_last_fragment()
                factory = BulletinFactory.of(frag) if frag is not None else BulletinFactory.global_()
                b = factory.createSimpleBulletin(icon_res, msg)
                b.setDuration(7000)
                b.show()
                return
            except Exception:
                pass
            BulletinHelper.show_info(msg)
        except Exception as e:
            log(f"Error showing updates bulletin: {e}")

    def _show_results_dialog(self):
        try:
            fragment = get_last_fragment()
            if not fragment:
                self._show_fallback_results()
                return

            activity = fragment.getParentActivity()
            if not activity:
                self._show_fallback_results()
                return

            if self._updates:
                try:
                    local = self._get_local_plugins()
                    kept = []
                    changed = False
                    for u in self._updates:
                        pid = u.get("plugin_id")
                        li = local.get(pid)
                        if li is None or not self._version_is_newer(str(u.get("channel_version", "")), str(li.get("version", ""))):
                            changed = True
                            continue
                        kept.append(u)
                    if changed:
                        self._updates = kept
                        self._store_last_results()
                        self._update_actionbar_icon()
                except Exception:
                    pass

            updates = self._updates
            up_to_date = self._up_to_date
            not_found = self._not_found

            if not updates and not up_to_date and not not_found:
                self._show_simple_result(self._s("no_plugins_to_check"))
                return

            self._build_results_dialog(activity, updates, up_to_date, not_found)

        except Exception as e:
            log(f"Error showing results dialog: {e}\n{traceback.format_exc()}")
            self._show_fallback_results()

    def _build_results_dialog(self, activity, updates, up_to_date, not_found):
        try:
            from android.widget import HorizontalScrollView, LinearLayout, TextView
            from android.view import Gravity
            from android.text import TextUtils

            pal = _M3Palette.resolve(activity)
            bold_tf = _m3_bold()
            sheet, root = _m3_create_sheet(activity, pal, focusable=False)

            title_tv = TextView(activity)
            title_tv.setText(self._s("results_title"))
            title_tv.setTextSize(22.0)
            title_tv.setTextColor(pal.onSurface)
            if bold_tf is not None:
                title_tv.setTypeface(bold_tf)
            title_tv.setPadding(0, 0, 0, _m3_dp(12))
            root.addView(title_tv)

            tabs_scroll = HorizontalScrollView(activity)
            tabs_scroll.setFillViewport(True)
            tabs_scroll.setHorizontalScrollBarEnabled(False)
            tabs_scroll.setBackground(_m3_shape(pal.surfaceContainer, 999, 999, 0))
            tabs_scroll.setPadding(_m3_dp(4), _m3_dp(4), _m3_dp(4), _m3_dp(4))
            tb_lp = LinearLayout.LayoutParams(-1, -2)
            tb_lp.bottomMargin = _m3_dp(10)
            root.addView(tabs_scroll, tb_lp)

            tabs_bar = LinearLayout(activity)
            tabs_bar.setOrientation(LinearLayout.HORIZONTAL)
            tabs_bar.setGravity(Gravity.CENTER_VERTICAL)
            tabs_scroll.addView(tabs_bar, LinearLayout.LayoutParams(-1, -2))

            content_holder = LinearLayout(activity)
            content_holder.setOrientation(LinearLayout.VERTICAL)
            max_h = _m3_dp(380)
            try:
                dm = activity.getResources().getDisplayMetrics()
                max_h = int(dm.heightPixels * 0.52)
            except Exception:
                pass
            ch_lp = LinearLayout.LayoutParams(-1, max_h)
            ch_lp.bottomMargin = _m3_dp(14)
            root.addView(content_holder, ch_lp)

            tabs = [
                ("tab_updates", updates, pal.primaryContainer, pal.onPrimaryContainer, pal.rippleOnContainer),
                ("tab_not_found", not_found, pal.warnBg, pal.warnFg, _m3_with_alpha(pal.warnFg, 0x26)),
                ("tab_up_to_date", up_to_date, pal.okBg, pal.okFg, _m3_with_alpha(pal.okFg, 0x26)),
            ]
            tab_views = []
            state = {"index": 0}

            def select(index):
                state["index"] = index
                for i, (pill, lbl_tv, cnt_tv) in enumerate(tab_views):
                    active = i == index
                    _, _, act_bg, act_fg, act_rip = tabs[i]
                    try:
                        if active:
                            pill.setBackground(_m3_ripple(act_bg, act_rip, 999, 999, 0))
                            lbl_tv.setTextColor(act_fg)
                            cnt_tv.setTextColor(act_fg)
                            cnt_tv.setBackground(_m3_shape(_m3_with_alpha(act_fg, 0x22), 999, 999, 0))
                        else:
                            pill.setBackground(_m3_ripple(0x00000000, pal.rippleOnSurface, 999, 999, 0))
                            lbl_tv.setTextColor(pal.onSurfaceVariant)
                            cnt_tv.setTextColor(pal.onSurfaceVariant)
                            cnt_tv.setBackground(_m3_shape(pal.surfaceContainerHigh, 999, 999, 0))
                    except Exception:
                        pass
                try:
                    content_holder.removeAllViews()
                    page = self._make_results_page(
                        activity,
                        index,
                        tabs,
                        pal=pal,
                        select_ignore=self._on_ignore_update,
                        open_entry=self._open_results_entry,
                        install_entry=self._on_install_single_update,
                    )
                    if page is not None:
                        content_holder.addView(page, LinearLayout.LayoutParams(-1, -1))
                except Exception as e:
                    log(f"Error building results page: {e}")

            for index, (key, entries, _, _, _) in enumerate(tabs):
                pill = LinearLayout(activity)
                pill.setOrientation(LinearLayout.HORIZONTAL)
                pill.setGravity(Gravity.CENTER)
                pill.setPadding(_m3_dp(10), _m3_dp(9), _m3_dp(10), _m3_dp(9))
                pill.setClickable(True)
                pill.setFocusable(True)

                lbl_tv = TextView(activity)
                lbl_tv.setText(self._s(key))
                lbl_tv.setTextSize(12.0)
                lbl_tv.setSingleLine(True)
                lbl_tv.setMaxLines(1)
                lbl_tv.setEllipsize(TextUtils.TruncateAt.END)
                if bold_tf is not None:
                    lbl_tv.setTypeface(bold_tf)
                pill.addView(lbl_tv, LinearLayout.LayoutParams(-2, -2))

                cnt_tv = TextView(activity)
                cnt_tv.setText(str(len(entries)))
                cnt_tv.setTextSize(11.0)
                cnt_tv.setSingleLine(True)
                cnt_tv.setMaxLines(1)
                cnt_tv.setGravity(Gravity.CENTER)
                if bold_tf is not None:
                    cnt_tv.setTypeface(bold_tf)
                cnt_tv.setPadding(_m3_dp(6), _m3_dp(1), _m3_dp(6), _m3_dp(1))
                cnt_lp = LinearLayout.LayoutParams(-2, -2)
                cnt_lp.leftMargin = _m3_dp(5)
                pill.addView(cnt_tv, cnt_lp)

                def _on_tab(v, i=index):
                    _m3_haptic(v)
                    select(i)

                pill.setOnClickListener(OnClickListener(_on_tab))
                tab_views.append((pill, lbl_tv, cnt_tv))
                tabs_bar.addView(pill, LinearLayout.LayoutParams(-2, -2, 1.0))

            initial_idx = 0 if updates else (2 if up_to_date else 1)
            select(initial_idx)

            if updates:
                update_all_btn = _m3_pill_button(
                    activity,
                    self._s("update_all"),
                    pal.primary,
                    pal.onPrimary,
                    pal.rippleOnPrimary,
                    on_click=lambda v: self._on_update_all_click(),
                )
                ua_lp = LinearLayout.LayoutParams(-1, -2)
                ua_lp.bottomMargin = _m3_dp(8)
                root.addView(update_all_btn, ua_lp)

            close_btn = _m3_pill_button(
                activity,
                self._s("close"),
                pal.surfaceContainerHigh,
                pal.onSurface,
                pal.rippleOnSurface,
                on_click=lambda v: sheet.dismiss(),
            )
            root.addView(close_btn, LinearLayout.LayoutParams(-1, -2))

            sheet.setCustomView(root)
            sheet.show()
            self._results_dialog_holder["dialog"] = sheet
            return sheet
        except Exception as e:
            log(f"Error building results dialog: {e}\n{traceback.format_exc()}")
            self._show_fallback_results()

    def _open_results_entry(self, entry):
        self._dismiss_results_dialog()
        self._open_card_message(entry)

    def _resolve_entry_file_sync(self, entry, timeout_s=25.0):
        try:
            fp = entry.get("file_path")
            if fp and os.path.isfile(str(fp)) and os.path.getsize(str(fp)) > 0:
                return str(fp), None
        except Exception:
            pass

        channel_id = entry.get("channel_id")
        channel_username = entry.get("channel_username") or ""
        message_id = entry.get("message_id")
        if message_id is None or (channel_id is None and not channel_username):
            return None, self._s("update_download_failed")

        done_ev = threading.Event()
        result = {"path": None, "error": None}

        def finish(path, err):
            result["path"] = path
            result["error"] = err
            done_ev.set()

        def poll_doc(file_loader, doc, msg, deadline):
            while not done_ev.is_set() and time.time() <= deadline:
                try:
                    fpath = file_loader.getPathToAttach(doc)
                    if fpath is not None and fpath.exists():
                        expected = max(int(getattr(doc, "size", 0) or 0), 1)
                        if fpath.length() >= expected:
                            entry["file_path"] = str(fpath)
                            finish(str(fpath), None)
                            return
                except Exception:
                    pass
                time.sleep(0.3)
            if not done_ev.is_set():
                finish(None, self._s("update_download_failed"))

        def fetch_msg(cid, access_hash):
            try:
                from java.util import ArrayList
                from java.lang import Integer as JInteger
                req = _tl_new_compat("org.telegram.tlgen.TLMethod_channels_getMessages", "org.telegram.tgnet.TLRPC$TL_channels_getMessages")
                inp = _tl_new_compat("org.telegram.tlgen.TLGen_InputChannel_inputChannel", "org.telegram.tgnet.TLRPC$TL_inputChannel")
                if req is None or inp is None:
                    finish(None, self._s("update_download_failed"))
                    return
                inp.channel_id = int(cid)
                inp.access_hash = int(access_hash)
                req.channel = inp
                req.id = ArrayList()
                _im = _tl_new_compat("org.telegram.tlgen.TLGen_InputMessage_inputMessageID")
                if _im is not None and req.getClass().getName().startswith("org.telegram.tlgen."):
                    _im.id = int(message_id)
                    req.id.add(_im)
                else:
                    req.id.add(JInteger(int(message_id)))

                def on_msgs(resp, err):
                    try:
                        if err is not None or resp is None:
                            finish(None, self._error_text(err, self._s("update_download_failed")))
                            return
                        msgs = getattr(resp, "messages", None)
                        if msgs is None or msgs.size() == 0:
                            finish(None, self._s("update_download_failed"))
                            return
                        target_msg = None
                        for i in range(int(msgs.size())):
                            m = msgs.get(i)
                            if int(getattr(m, "id", 0)) == int(message_id):
                                target_msg = m
                                break
                        if target_msg is None:
                            target_msg = msgs.get(0)
                        media = getattr(target_msg, "media", None)
                        doc = getattr(media, "document", None) if media is not None else None
                        if doc is None:
                            finish(None, self._s("update_download_failed"))
                            return
                        fl = get_file_loader()
                        if fl is None:
                            finish(None, self._s("update_download_failed"))
                            return
                        fpath = fl.getPathToAttach(doc)
                        if fpath is not None and fpath.exists():
                            expected = max(int(getattr(doc, "size", 0) or 0), 1)
                            if fpath.length() >= expected:
                                entry["file_path"] = str(fpath)
                                finish(str(fpath), None)
                                return
                        p_high = getattr(FileLoader, "PRIORITY_HIGH", 1)
                        fl.loadFile(doc, target_msg, p_high, 0)
                        threading.Thread(
                            target=poll_doc,
                            args=(fl, doc, target_msg, time.time() + timeout_s),
                            daemon=True,
                        ).start()
                    except Exception as ex:
                        log(f"Error handling fetched plugin message: {ex}")
                        finish(None, self._s("update_download_failed"))

                self._send_tg_request(req, on_msgs)
            except Exception as ex:
                log(f"Error fetching plugin message: {ex}")
                finish(None, self._s("update_download_failed"))

        try:
            mc = get_messages_controller()
            chat = mc.getChat(int(channel_id)) if (mc is not None and channel_id is not None) else None
            ah = getattr(chat, "access_hash", 0) if chat is not None else 0
            if chat is not None and int(getattr(chat, "id", 0) or 0) > 0 and ah:
                fetch_msg(int(chat.id), int(ah))
            elif channel_username:
                req = _tl_new_compat("org.telegram.tlgen.TLMethod_contacts_resolveUsername", "org.telegram.tgnet.TLRPC$TL_contacts_resolveUsername")
                if req is None:
                    finish(None, self._s("update_download_failed"))
                    return
                req.username = str(channel_username).lstrip("@")

                def on_res(resp, err):
                    try:
                        if err is not None or resp is None:
                            finish(None, self._s("update_download_failed"))
                            return
                        chats = getattr(resp, "chats", None)
                        if chats is None or chats.size() == 0:
                            finish(None, self._s("update_download_failed"))
                            return
                        if mc is not None:
                            mc.putChats(chats, False)
                        c = chats.get(0)
                        fetch_msg(int(c.id), int(c.access_hash))
                    except Exception:
                        finish(None, self._s("update_download_failed"))

                self._send_tg_request(req, on_res)
            else:
                return None, self._s("update_download_failed")
        except Exception as ex:
            log(f"Error resolving entry file: {ex}")
            return None, self._s("update_download_failed")

        done_ev.wait(timeout_s + 5.0)
        return result["path"], result["error"]

    def _on_install_single_update(self, entry):
        if getattr(self, "_installing_update", False):
            return
        self._installing_update = True
        name = str(entry.get("name") or entry.get("plugin_id") or "")

        try:
            fp = entry.get("file_path")
            if fp and os.path.isfile(str(fp)) and os.path.getsize(str(fp)) > 0:
                self._installing_update = False
                self._open_standard_install_dialog(str(fp))
                return
        except Exception:
            pass

        BulletinHelper.show_info(self._s("preparing_update", name))

        def work():
            try:
                path, err = self._resolve_entry_file_sync(entry)
            except Exception as ex:
                path, err = None, str(ex)
            finally:
                self._installing_update = False

            if path:
                run_on_ui_thread(lambda p=path: self._open_standard_install_dialog(p))
            else:
                msg = err or self._s("update_download_failed")
                run_on_ui_thread(lambda m=msg: BulletinHelper.show_error(m))

        threading.Thread(target=work, daemon=True).start()

    def _open_standard_install_dialog(self, file_path):
        try:
            fragment = get_last_fragment()
            if not fragment:
                return
            if jclass is None:
                return
            PluginsController = jclass("com.exteragram.messenger.plugins.PluginsController")
            ctrl = PluginsController.getInstance()
            if ctrl is None:
                return
            self._dismiss_results_dialog()
            try:
                ctrl.showInstallDialog(fragment, str(file_path), True)
            except Exception:
                ctrl.showInstallDialog(fragment, str(file_path))
        except Exception as e:
            log(f"Error opening standard install dialog: {e}\n{traceback.format_exc()}")
            BulletinHelper.show_error(self._s("update_download_failed"))

    def _on_update_all_click(self):
        if getattr(self, "_updating_all", False):
            return
        updates = list(getattr(self, "_updates", []) or [])
        if not updates:
            return
        self._updating_all = True
        self._dismiss_results_dialog()

        self._silent_mode = False
        self._progress = 0
        self._progress_ts = 0
        self._last_progress_message = self._s("updating_all_title")
        self._show_loading_dialog()

        def work():
            updated = 0
            failed = 0
            try:
                ordered = sorted(updates, key=lambda u: 1 if u.get("plugin_id") == __id__ else 0)
                total = len(ordered)
                PluginsController = jclass("com.exteragram.messenger.plugins.PluginsController")
                FileCls = jclass("java.io.File")
                CallbackCls = jclass("org.telegram.messenger.Utilities$Callback")
                ctrl = PluginsController.getInstance()

                class _InstallCb(dynamic_proxy(CallbackCls)):
                    def __init__(self, ev, box):
                        super().__init__()
                        self._ev = ev
                        self._box = box

                    def run(self, err):
                        self._box["err"] = err
                        self._ev.set()

                for idx, entry in enumerate(ordered):
                    if not getattr(self, "_updating_all", False):
                        break
                    name = str(entry.get("name") or entry.get("plugin_id") or "")
                    pct = max(1, int((idx * 100) / max(total, 1)))
                    self._set_progress(pct, self._s("updating_progress", idx + 1, total, name), force=True)

                    path, err = self._resolve_entry_file_sync(entry)
                    if not path:
                        failed += 1
                        continue

                    try:
                        engine = ctrl.getPluginEngine(FileCls(path))
                        if engine is None:
                            failed += 1
                            continue
                        ev = threading.Event()
                        box = {"err": None}
                        cb = _InstallCb(ev, box)
                        try:
                            engine.loadPluginFromFile(path, None, cb, None)
                        except TypeError:
                            engine.loadPluginFromFile(path, None, cb)
                        ev.wait(20.0)
                        if box["err"]:
                            log(f"loadPluginFromFile error for {name}: {box['err']}")
                            failed += 1
                        else:
                            updated += 1
                    except Exception as ex:
                        log(f"Update all item error ({name}): {ex}")
                        failed += 1
            except Exception as e:
                log(f"Update all fatal error: {e}\n{traceback.format_exc()}")
            finally:
                self._updating_all = False

            try:
                self._reconcile_stored_updates()
            except Exception:
                pass
            run_on_ui_thread(self._dismiss_loading_dialog)
            run_on_ui_thread(self._inject_icon_now)
            if failed == 0:
                run_on_ui_thread(lambda u=updated: BulletinHelper.show_success(self._s("update_all_done", u)))
            else:
                run_on_ui_thread(lambda u=updated, f=failed: BulletinHelper.show_info(self._s("update_all_partial", u, f)))

        threading.Thread(target=work, daemon=True).start()

    def _open_card_message(self, entry):
        try:
            channel_id = entry.get("channel_id")
            message_id = entry.get("message_id")
            if channel_id is None or message_id is None:
                BulletinHelper.show_info(self._s("not_found_hint"))
                return
            self._open_message(channel_id, message_id)
        except Exception as e:
            log(f"Error opening card message: {e}")

    def _make_results_page(self, activity, index, tabs, pal=None, select_ignore=None, open_entry=None, install_entry=None):
        try:
            from android.widget import LinearLayout, ScrollView, TextView
            from android.view import Gravity

            if pal is None:
                pal = _M3Palette.resolve(activity)

            key, entries = tabs[index][0], tabs[index][1]
            holder = ScrollView(activity)
            holder.setVerticalScrollBarEnabled(False)
            list_layout = LinearLayout(activity)
            list_layout.setOrientation(LinearLayout.VERTICAL)
            holder.addView(list_layout, LinearLayout.LayoutParams(-1, -2))

            if not entries:
                empty_card = LinearLayout(activity)
                empty_card.setOrientation(LinearLayout.VERTICAL)
                empty_card.setBackground(_m3_shape(pal.surfaceContainer, 20, 20, pal.outlineVariant))
                empty_card.setPadding(_m3_dp(20), _m3_dp(22), _m3_dp(20), _m3_dp(22))
                empty_tv = TextView(activity)
                empty_tv.setText(self._s(key + "_empty"))
                empty_tv.setTextSize(14.0)
                empty_tv.setTextColor(pal.onSurfaceVariant)
                empty_tv.setGravity(Gravity.CENTER)
                empty_card.addView(empty_tv)
                ec_lp = LinearLayout.LayoutParams(-1, -2)
                ec_lp.topMargin = _m3_dp(6)
                list_layout.addView(empty_card, ec_lp)
                return holder

            desc = TextView(activity)
            desc.setText(self._s(key + "_desc"))
            desc.setTextSize(13.5)
            desc.setTextColor(pal.onSurfaceVariant)
            desc.setPadding(_m3_dp(4), _m3_dp(4), _m3_dp(4), _m3_dp(10))
            list_layout.addView(desc)

            total = len(entries)
            for idx, entry in enumerate(entries):
                try:
                    top_r = 20 if idx == 0 else 6
                    bot_r = 20 if idx == total - 1 else 6
                    card = self._make_plugin_card(
                        activity,
                        key,
                        entry,
                        select_ignore,
                        open_entry,
                        install_entry=install_entry,
                        pal=pal,
                        top_r=top_r,
                        bot_r=bot_r,
                        is_last=(idx == total - 1),
                    )
                    list_layout.addView(card)
                except Exception as e:
                    log(f"Error building card: {e}")
            return holder
        except Exception as e:
            log(f"Error making results page: {e}")
            try:
                from android.widget import LinearLayout
                return LinearLayout(activity)
            except Exception:
                return None

    def _make_plugin_card(self, activity, kind, entry, select_ignore, open_entry, install_entry=None, pal=None, top_r=20, bot_r=20, is_last=True):
        from android.widget import LinearLayout, TextView
        from android.view import Gravity

        if pal is None:
            pal = _M3Palette.resolve(activity)
        bold_tf = _m3_bold()

        clickable = kind in ("tab_updates", "tab_up_to_date") and open_entry is not None

        card = LinearLayout(activity)
        card.setOrientation(LinearLayout.VERTICAL)
        if clickable:
            card.setBackground(_m3_ripple(pal.surfaceContainer, pal.rippleOnSurface, top_r, bot_r, 0))
            card.setClickable(True)
            card.setFocusable(True)
        else:
            card.setBackground(_m3_shape(pal.surfaceContainer, top_r, bot_r, 0))
        card.setPadding(_m3_dp(16), _m3_dp(13), _m3_dp(14), _m3_dp(13))

        header_row = LinearLayout(activity)
        header_row.setOrientation(LinearLayout.HORIZONTAL)
        header_row.setGravity(Gravity.CENTER_VERTICAL)

        left_col = LinearLayout(activity)
        left_col.setOrientation(LinearLayout.VERTICAL)

        name_view = TextView(activity)
        name_view.setText(str(entry.get("name") or entry.get("plugin_id") or "?"))
        name_view.setTextSize(15.5)
        name_view.setTextColor(pal.onSurface)
        if bold_tf is not None:
            name_view.setTypeface(bold_tf)
        left_col.addView(name_view)

        meta_row = LinearLayout(activity)
        meta_row.setOrientation(LinearLayout.HORIZONTAL)
        meta_row.setGravity(Gravity.CENTER_VERTICAL)
        mr_lp = LinearLayout.LayoutParams(-1, -2)
        mr_lp.topMargin = _m3_dp(6)

        pill_text = ""
        pill_bg = pal.secondaryContainer
        pill_fg = pal.onSecondaryContainer
        channel_text = ""

        if kind == "tab_updates":
            try:
                pill_text = self._s("version_same_line", entry.get("local_version", "?"), entry.get("channel_version", "?"))
                pill_bg = pal.primaryContainer
                pill_fg = pal.onPrimaryContainer
                suffix = self._s("channel_suffix", entry.get("channel_username", ""))
                if suffix and suffix != "@":
                    channel_text = suffix
            except Exception:
                pass
        elif kind == "tab_up_to_date":
            try:
                v = str(entry.get("version", ""))
                pill_text = ("v" + v) if v and not v.lower().startswith("v") else v
                pill_bg = pal.okBg
                pill_fg = pal.okFg
                suffix = self._s("channel_suffix", entry.get("channel_username", ""))
                if suffix and suffix != "@":
                    channel_text = suffix
            except Exception:
                pass
        else:
            try:
                pill_text = self._s("not_found_hint")
                pill_bg = pal.warnBg
                pill_fg = pal.warnFg
            except Exception:
                pass

        if pill_text:
            badge_tv = TextView(activity)
            badge_tv.setText(pill_text)
            badge_tv.setTextSize(12.0)
            badge_tv.setTextColor(pill_fg)
            if bold_tf is not None:
                badge_tv.setTypeface(bold_tf)
            badge_tv.setBackground(_m3_shape(pill_bg, 999, 999, 0))
            badge_tv.setPadding(_m3_dp(10), _m3_dp(3), _m3_dp(10), _m3_dp(3))
            meta_row.addView(badge_tv)

        if channel_text:
            ch_tv = TextView(activity)
            ch_tv.setText(channel_text)
            ch_tv.setTextSize(12.5)
            ch_tv.setTextColor(pal.onSurfaceVariant)
            ch_lp = LinearLayout.LayoutParams(-2, -2)
            ch_lp.leftMargin = _m3_dp(8)
            meta_row.addView(ch_tv, ch_lp)

        if pill_text or channel_text:
            left_col.addView(meta_row, mr_lp)

        header_row.addView(left_col, LinearLayout.LayoutParams(0, -2, 1.0))

        if kind == "tab_updates" and install_entry is not None:
            try:
                from android.widget import ImageView
                dl_btn = ImageView(activity)
                R_drawable = jclass("org.telegram.messenger.R$drawable") if jclass is not None else None
                dl_res = getattr(R_drawable, "msg_download", 0) if R_drawable is not None else 0
                if dl_res:
                    dl_btn.setImageResource(dl_res)
                dl_btn.setColorFilter(pal.onPrimaryContainer)
                dl_btn.setScaleType(ImageView.ScaleType.CENTER_INSIDE)
                dl_btn.setPadding(_m3_dp(7), _m3_dp(7), _m3_dp(7), _m3_dp(7))
                dl_btn.setBackground(_m3_ripple(pal.primaryContainer, pal.rippleOnContainer, 999, 999, 0))
                dl_btn.setClickable(True)
                dl_btn.setFocusable(True)

                def _on_dl(v, e=entry):
                    _m3_haptic(v)
                    install_entry(e)

                dl_btn.setOnClickListener(OnClickListener(_on_dl))
                d_lp = LinearLayout.LayoutParams(_m3_dp(34), _m3_dp(34))
                d_lp.leftMargin = _m3_dp(8)
                header_row.addView(dl_btn, d_lp)
            except Exception:
                pass

        if kind == "tab_updates" and select_ignore is not None:
            try:
                cross = TextView(activity)
                cross.setText("\u2715")
                cross.setTextSize(13.5)
                cross.setTextColor(pal.errorFg)
                if bold_tf is not None:
                    cross.setTypeface(bold_tf)
                cross.setGravity(Gravity.CENTER)
                cross.setBackground(_m3_ripple(pal.errorBg, pal.rippleOnError, 999, 999, 0))
                cross.setClickable(True)
                cross.setFocusable(True)

                def _on_ign(v, e=entry):
                    _m3_haptic(v)
                    select_ignore(e)

                cross.setOnClickListener(OnClickListener(_on_ign))
                c_lp = LinearLayout.LayoutParams(_m3_dp(34), _m3_dp(34))
                c_lp.leftMargin = _m3_dp(8)
                header_row.addView(cross, c_lp)
            except Exception:
                pass

        card.addView(header_row)

        if clickable:
            try:
                def _on_card(v, e=entry):
                    _m3_haptic(v)
                    open_entry(e)

                card.setOnClickListener(OnClickListener(_on_card))
            except Exception:
                pass

        params = LinearLayout.LayoutParams(-1, -2)
        if not is_last:
            params.bottomMargin = _m3_dp(3)
        card.setLayoutParams(params)
        return card

    def _open_message(self, channel_id, message_id):
        try:
            fragment = get_last_fragment()
            if not fragment:
                return

            bundle = Bundle()
            bundle.putLong("chat_id", channel_id)
            bundle.putInt("message_id", message_id)

            chat_activity = ChatActivity(bundle)
            fragment.presentFragment(chat_activity)

        except Exception as e:
            log(f"Error opening message: {e}\n{traceback.format_exc()}")
            BulletinHelper.show_error(self._s("failed_open"))

    def _show_fallback_results(self):
        try:
            updates = getattr(self, "_updates", [])
            up_to_date = getattr(self, "_up_to_date", [])
            not_found = getattr(self, "_not_found", [])

            parts = []

            if updates:
                lines = [self._s("updates_header", len(updates))]
                for u in updates:
                    lines.append(self._s("update_line", u['name']))
                    lines.append(self._s("version_line", u['local_version'], u['channel_version'], u['channel_username']))
                parts.append("\n".join(lines))

            if up_to_date:
                parts.append(self._s("up_to_date_header", len(up_to_date)))

            if not_found:
                lines = [self._s("not_found_header", len(not_found))]
                for n in not_found:
                    name = n.get("name") if isinstance(n, dict) else n
                    lines.append(self._s("not_found_item", name))
                parts.append("\n".join(lines))

            if not parts:
                msg = self._s("no_plugins_to_check")
            else:
                msg = "\n\n".join(parts)

            self._show_simple_result(msg)
        except Exception as e:
            log(f"Error in fallback results: {e}")
            BulletinHelper.show_info(self._s("check_complete"))

    def _show_simple_result(self, message):
        try:
            fragment = get_last_fragment()
            if not fragment:
                BulletinHelper.show_info(str(message)[:100])
                return

            activity = fragment.getParentActivity()
            if not activity:
                BulletinHelper.show_info(str(message)[:100])
                return

            from android.widget import LinearLayout, ScrollView, TextView

            pal = _M3Palette.resolve(activity)
            bold_tf = _m3_bold()
            dlg, card = _m3_create_dialog(activity, pal, cancelable=True)

            title_tv = TextView(activity)
            title_tv.setText(self._s("plugin_name"))
            title_tv.setTextSize(19.0)
            title_tv.setTextColor(pal.onSurface)
            if bold_tf is not None:
                title_tv.setTypeface(bold_tf)
            title_tv.setPadding(0, 0, 0, _m3_dp(10))
            card.addView(title_tv)

            scr = ScrollView(activity)
            scr.setVerticalScrollBarEnabled(False)
            msg_tv = TextView(activity)
            msg_tv.setText(str(message))
            msg_tv.setTextSize(14.5)
            msg_tv.setTextColor(pal.onSurfaceVariant)
            msg_tv.setLineSpacing(float(_m3_dp(3)), 1.0)
            scr.addView(msg_tv)
            scr_lp = LinearLayout.LayoutParams(-1, -2)
            scr_lp.bottomMargin = _m3_dp(18)
            card.addView(scr, scr_lp)

            ok_btn = _m3_pill_button(
                activity,
                self._s("ok"),
                pal.primary,
                pal.onPrimary,
                pal.rippleOnPrimary,
                on_click=lambda v: dlg.dismiss(),
            )
            card.addView(ok_btn, LinearLayout.LayoutParams(-1, -2))

            dlg.show()
        except Exception as e:
            log(f"Error showing result dialog: {e}")
            BulletinHelper.show_info(str(message)[:100])

# __DEX_BEGIN__
_DEX_PAYLOAD = ""
# __DEX_END__
