VERSION = '5.81'

# https://oauth.vk.com/authorize?client_id=2685278&display=page&redirect_uri=https://oauth.vk.com/blank.html&scope=472158&response_type=token&v=5.78
TOKEN = "abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890"
TELEGRAM = "123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi"
BOT_ID = "494980833"
ADMIN = 59966138
TELEGRAM_ADMIN = 34651378

APPEAL = "альф"
TRIGGER = r'(?:\s|^)' + APPEAL + r"[а-яё]*\b"
CASE_INSENSITIVE = r'(?:\s|^)((?!{})[{}])|({}[а-яё]*[А-ЯЁ])\b'.format(
    APPEAL, ']['.join([c.lower() + c.upper() for c in APPEAL]), APPEAL)

IMAGES_DIR = "plugins/image/"

ANTIKEY = "abcdef123457890abcdef1234567890"
#############################
stats = dict(
    sent=dict(
        min=None,
        max=None,
        sum=0,
        count=0),
    get=dict(
        min=None,
        max=None,
        sum=0,
        count=0),
    run=0,
    cmd_stats={})

redirect_reports_to_chat = False
