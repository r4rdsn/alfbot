from db import database
from config import *

import vk_api
import nude
import re
import requests
from datetime import datetime
from python3_anticaptcha.ImageToTextTask import ImageToTextTask
from time import time
from utils.logger import logger, c
from telebot import TeleBot
from shutil import copyfile
from uuid import uuid4


tgbot = TeleBot(TELEGRAM)


CAPTCHA_LOCKER = False


class Upload(vk_api.VkUpload):
    def photo_messages(self, photo, user_id, chat_id, moderate=True):
        alias = str(uuid4())[:8]
        path = '/var/www/web/pics/{}.png'.format(alias)
        copyfile(photo, path)

        if moderate:
            pic_id = None
        else:
            result = super(Upload, self).photo_messages(photo)[0]['id']
            pic_id = result

        user = database.users.find_one({'_id': user_id})
        chat = database.chats.find_one({'_id': chat_id}) if chat_id else {}
        database.pics.insert_one(
            {'id': pic_id,
             'date': datetime.now(),
             'alias': alias,
             'seen': [],
             'user': user_id,
             'moderable': moderate and (user.get('stories', True) and (chat.get('stories', True) if chat else True))}
        )
        return [{'id': alias if moderate else result}]


def captcha_handler(captcha):
    global CAPTCHA_LOCKER
    CAPTCHA_LOCKER = True

    '''
    task_params = {
        "clientKey": ANTIKEY,
        "task": {
            "type": "ImageToTextTask",
            "body": b64encode(captcha.get_image()).decode('utf-8'),
            "phrase": False,
            "case": False,
            "numeric": False,
            "math": 0,
            "minLength": 0,
            "maxLength": 0
        }
    }

    task = None
    while not task or task['errorId'] > 0:
        task = requests.post("https://api.anti-captcha.com/createTask", json=task_params).json()
        print(task)
        logger.info("{}создал задание для антикапчи: {}{}".format(c.br, task['taskId'], c.e))
    '''

    logger.info(f'{c.br}поймал капчу{c.e}')

    try:
        # task_result = re.search(r"^OK\|(.*)", task).group(1)

        '''
        key_params = {
            "clientKey": ANTIKEY,
            "taskId": task['taskId']
        }

        key = None
        while not key or key['errorId'] > 0 or key['status'] == "processing":
            key = requests.post("https://api.anti-captcha.com/getTaskResult", data=key_params).json()
            print(key)
        '''

        key = ImageToTextTask(anticaptcha_key=ANTIKEY, save_format='const').captcha_handler(captcha_raw=captcha.get_image())
        CAPTCHA_LOCKER = False
        return captcha.try_again(key['solution']['text'])

    except AttributeError:
        from bot import safe_shutdown
        logger.critical("на счёте недостаточно средств")
        safe_shutdown()


vk_session = vk_api.VkApi(token=TOKEN,
                          api_version=VERSION,
                          captcha_handler=captcha_handler)
vk = vk_session.get_api()
# tg = TeleBot(token=TELEGRAM)


def save_photo(img, directory=None, from_telegram=None):
    if from_telegram:
        img_file = tgbot.get_file(img)
        img_url = 'https://api.telegram.org/file/bot{}/{}'.format(TELEGRAM, img_file.file_path)
    else:
        if "access_key" in img:
            sizes = vk.photos.getById(
                photos="{}_{}_{}".format(
                    img["owner_id"],
                    img["id"],
                    img["access_key"]),
                photo_sizes=1
            )[0]["sizes"]
        else:
            sizes = vk.photos.getById(
                photos="{}_{}".format(
                    img["owner_id"],
                    img["id"]),
                photo_sizes=1
            )[0]["sizes"]

        for s in sizes:
            if s["type"] == "x":
                img_url = s["url"]
                break

    content = requests.get(img_url).content
    if directory is None:
        return content

    with open(directory, 'wb') as f:
        f.write(content)

    return directory


def antiban(photos, message, peer_id, message_id, creative):
    with vk_api.VkRequestsPool(vk_session) as pool:
        aliases = []
        user_id = None
        for photo_id in photos:
            pool.method(
                'photos.delete',
                {'photo_id': photo_id}
            )
            alias = database.pics.find_one({'id': int(photo_id)})
            if alias:
                aliases.append(alias['alias'])
                user_id = alias['user']
        pool.method(
            'messages.edit',
            {'peer_id': peer_id,
             'message_id': message_id,
             'message': (
                 ((message + '\n\n') if message else '') + '\n'.join(aliases) +
                 ('\n\nпрочти: https://vk.com/page-154368878_54002930' if not creative else '')) if aliases else ')'}
        )
    if user_id and not creative:
        database.users.update_one({'_id': user_id}, {'$set': {'creative': True}})


def send(message, protect=True, creative=True, **kwargs):
    to = kwargs.get("to", ADMIN)
    sent_stats = stats["sent"]

    if isinstance(message, tuple):
        data = {}
        if len(message) > 2:
            data["forward_messages"] = message[2]
        data["message"] = message[0]
        attachment = message[1]

    elif isinstance(message, dict):
        attachment = None
        data = {"attachment": "", "message": ""}
        data.update(message)

    else:
        data = {}
        attachment = None
        data["message"] = message
        data["attachment"] = ""

    if not CAPTCHA_LOCKER:
        data["peer_id"] = to

        before_send = time()

        data["message"] = re.sub(
            r'(https?://)?(\w{1,63}\.)?\w{1,63}(?<!vk)\.([a-zA-Z]{2,}|укр|рф|сайт|онлайн|дети|москва|бг|срб|бел|рус)(/\w{,63})*/?',
            '[ссылка удалена]',
            data["message"]) if protect else data["message"]

        data["attachment"] = attachment

        if attachment and protect:
            photos = re.findall(r'\bphoto{}_([a-f0-9]+)\b'.format(BOT_ID), attachment)
            if photos:
                aliases = ['https://alfbot.xyz/pics/' + i for i in photos]
                data["attachment"] = ""
                data["message"] = ((data["message"] + '\n\n') if data["message"] else '') + '\n'.join(aliases)
                if not creative:
                    alias = database.pics.find_one({'alias': photos[0]})
                    if alias:
                        data["message"] += '\n\nпрочти: https://vk.com/page-154368878_54002930'
                        database.users.update_one({'_id': alias['user']}, {'$set': {'creative': True}})

        message_id = vk_session.method("messages.send", data)

        # if protect and isinstance(attachment, str):
        #     photos = re.findall(r'\bphoto{}_(\d+)\b'.format(BOT_ID), attachment])
        #     if photos:
        #         Timer(30, antiban, args=(photos, data['message'], to, message_id, creative)).start()

        sent_time = time() - before_send

        try:
            if sent_time < sent_stats["min"]:
                sent_stats["min"] = sent_time
            elif sent_time >= sent_stats["max"]:
                sent_stats["max"] = sent_time

        except TypeError:
            sent_stats["min"] = sent_time
            sent_stats["max"] = sent_time

        sent_stats["sum"] += sent_time
        sent_stats["count"] += 1

    return data["message"], data["attachment"]


def dangerous_attach(image, user_id, command, remove_directory=None):
    return False
    '''
    if api.dangerous_attach(buff):
        database.petuchi.insert_one(
            {'id': user_id,
             'time': 0,
             'reason': "отправление небезопасного контента в {}".format(command),
             'mute': True,
             'ban_time': time(),
             'from': int(BOT_ID)})
        with open('/root/alfbot/bans/{}.jpg'.format(user_id), 'wb') as f:
            f.write(content)
    '''

    n = nude.Nude(image)
    n.parse()
    # print(n.result, n.inspect(), len(n.detected_regions), len(n.skin_regions), float(sum([len(skin_region) for skin_region in n.skin_regions])) / n.total_pixels, sep='|')
    # return nude.is_nude(image)
    return (float(sum([len(skin_region) for skin_region in n.skin_regions])) / n.total_pixels * 100) > 40


def shutdown():
    from bot import safe_shutdown
    safe_shutdown()


class Shutdown(Exception):
    pass
