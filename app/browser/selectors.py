# Centralized Jimeng page selectors.
# When Jimeng redesigns their UI, update selectors here only.

JIMENG_URL = "https://jimeng.jianying.com/ai-tool/generate?workspace=0"

SELECTORS = {
    # Model selection
    "model_button": "button:has-text('Seedance')",
    "model_option_2_0": "text=Seedance 2.0 >>nth=0",
    "model_option_2_0_fast": "text=Seedance 2.0 Fast",

    # Generation type
    "generation_type_dropdown": "text=视频生成",

    # Reference mode selection
    "mode_dropdown": "button:has-text('全能参考'), button:has-text('首尾帧'), button:has-text('智能多帧')",
    "mode_universal": "text=全能参考",
    "mode_first_last_frame": "text=首尾帧",
    "mode_smart_multi_frame": "text=智能多帧",

    # Reference image upload
    "upload_area": "div:has-text('参考内容') >> input[type='file']",
    "upload_area_fallback": "input[type='file']",

    # Prompt input
    "prompt_input": "textarea",

    # Aspect ratio
    "aspect_ratio_button": "button:has-text('16:9'), button:has-text('9:16'), button:has-text('1:1')",
    "aspect_16_9": "text=16:9",
    "aspect_9_16": "text=9:16",
    "aspect_1_1": "text=1:1",

    # Duration
    "duration_button": "button:has-text('4s'), button:has-text('8s')",
    "duration_4s": "text=4s",
    "duration_8s": "text=8s",

    # Generate button
    "generate_button": "button[class*='submit'], button:has-text('生成')",

    # Result detection
    "generating_indicator": "text=生成中, text=排队中",
    "video_result": "video source, video[src]",
    "download_button": "button:has-text('下载')",

    # Error detection
    "moderation_error": "text=审核未通过, text=内容违规, text=不符合",
    "error_toast": "[class*='toast'][class*='error'], [class*='notice'][class*='error']",

    # Login state
    "login_indicator": "[class*='avatar'], [class*='user-info']",
    "login_required": "text=登录, text=请先登录",
}

MODE_SELECTOR_MAP = {
    "universal": "mode_universal",
    "first_last_frame": "mode_first_last_frame",
    "smart_multi_frame": "mode_smart_multi_frame",
}

ASPECT_SELECTOR_MAP = {
    "16:9": "aspect_16_9",
    "9:16": "aspect_9_16",
    "1:1": "aspect_1_1",
}

DURATION_SELECTOR_MAP = {
    4: "duration_4s",
    8: "duration_8s",
}
