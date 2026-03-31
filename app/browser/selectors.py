# Centralized Jimeng page selectors.
# Based on actual browser inspection of jimeng.jianying.com (2026-03-30).
# When Jimeng redesigns their UI, update selectors here only.
#
# The video generation interface uses Playwright accessibility roles (combobox,
# listbox, option, button, textbox) rather than CSS selectors. This makes
# the automation resilient to CSS class changes.

JIMENG_URL = "https://jimeng.jianying.com/ai-tool/generate?workspace=0&type=video"

# All UI controls are accessed via Playwright role-based locators.
# The combobox controls open a listbox with option elements when clicked.

# --- Model selection (combobox) ---
# Current text shown in combobox: e.g. "Seedance 2.0 Fast"
# Clicking opens a listbox with options.
MODEL_OPTIONS = {
    "seedance-2.0-fast": "Seedance 2.0 Fast",
    "seedance-2.0": "Seedance 2.0",
    "seedance-1.5-pro": "Seedance 1.5 Pro",
    "seedance-1.0": "Seedance 1.0",
    "seedance-1.0-fast": "Seedance 1.0 Fast",
}

# --- Reference mode selection (combobox) ---
# Current text shown: e.g. "首尾帧"
# Clicking opens a listbox with options.
MODE_OPTIONS = {
    "universal": "全能参考",
    "first_last_frame": "首尾帧",
    "smart_multi_frame": "智能多帧",
}

# --- Aspect ratio (button → tooltip with radiogroup) ---
# Clicking the ratio button opens a tooltip with radio options.
ASPECT_RATIO_OPTIONS = {
    "21:9": "21:9",
    "16:9": "16:9",
    "4:3": "4:3",
    "1:1": "1:1",
    "3:4": "3:4",
    "9:16": "9:16",
}

# --- Duration (combobox) ---
# Current text shown: e.g. "5s"
# Clicking opens a listbox with options "4s" through "15s".
DURATION_OPTIONS = {i: f"{i}s" for i in range(4, 16)}

# --- Prompt input ---
# A textbox with placeholder containing "输入文字，描述你想创作的画面内容"
PROMPT_PLACEHOLDER_FRAGMENT = "输入文字"

# --- Reference frame upload ---
# Two clickable divs labeled "首帧" and "尾帧" (for first_last_frame mode).
# For universal/smart_multi_frame modes, a "+" button area is shown instead.
FIRST_FRAME_LABEL = "首帧"
LAST_FRAME_LABEL = "尾帧"

# --- Submit button ---
# A button that is disabled until prompt + reference images are provided.
# It has no stable text label — located as the last button in the toolbar area.

# --- Result detection ---
# After clicking submit, results appear in the generation history list.
# Each result shows: model name, duration, "详细信息" link, video thumbnail.
# The video can be found via video element or download button.
RESULT_INDICATORS = {
    "generating": "生成中",
    "queuing": "排队中",
    "video_element": "video",
    "download_button": "下载",
}

# --- Error detection ---
MODERATION_ERRORS = ["审核未通过", "内容违规", "不符合"]

# --- Login state ---
LOGIN_INDICATOR = "基础会员"  # Visible when logged in (shows membership level)
LOGIN_REQUIRED = "登录"  # Visible when not logged in

# --- Internal API endpoints ---
# These are called directly using the browser session cookies, bypassing DOM interaction.
JIMENG_API_BASE = "https://jimeng.jianying.com"
JIMENG_API_PARAMS = "aid=513695&web_version=7.5.0&da_version=3.3.12&aigc_features=app_lip_sync"

API_ENDPOINTS = {
    "get_history_queue_info": f"{JIMENG_API_BASE}/mweb/v1/get_history_queue_info?{JIMENG_API_PARAMS}",
    "get_history_by_ids": f"{JIMENG_API_BASE}/mweb/v1/get_history_by_ids?{JIMENG_API_PARAMS}&device_platform=web&region=cn",
    "user_credit": f"{JIMENG_API_BASE}/commerce/v1/benefits/user_credit",
}

# --- Status codes ---
TASK_STATUS_GENERATING = 0
ITEM_STATUS_COMPLETED = 144
REVIEW_STATUS_APPROVED = 1
QUEUE_STATUS_RENDERING = 2
