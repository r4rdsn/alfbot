from config import ADMIN, TRIGGER, CASE_INSENSITIVE, BOT_ID
from pickles import pickles
from api import vk, vk_session, tgbot
from utils import pluginsystem
from utils.logger import log_incoming_message, log_outcoming_message
from db import database

from vk_api import VkRequestsPool
import re

DOWNLOAD_LIMIT = 20 * 1024 * 1024  # 20 MiB


def telegram_responder(tg_message, files=None):
    vk_user = database.links.find_one({'tg': tg_message.from_user.id})
    if not vk_user or vk_user['vk'] in pickles.botlist or (
        database.petuchi.find_one({'id': vk_user['vk'], 'mute': True}) and
        vk_user['vk'] != ADMIN
    ):
        return

    message = {
        'id': tg_message.message_id,
        'user_id': vk_user['vk'],
	'peer_id': vk_user['vk'],
        'body': tg_message.text if tg_message.text is not None else '',
        'date': tg_message.date,
        'reply_to_message': tg_message.reply_to_message,
        'from_telegram': True
    }

    handling_code = '''
    var user = API.users.get({"user_ids": %d, "fields": "sex,city,is_friend"})[0];
    var sub = false;
    if (user.is_friend) {
        sub = API.groups.isMember({"group_id": 135209264, "user_id": user.id});
        if (sub) {
            API.friends.delete({"user_id": user.id});
        }
    }
    return [user, sub];
    ''' % message['user_id']

    user, sub = vk.execute(code=handling_code)
    if sub:
        tgbot.send_message(
            tg_message.chat.id,
            'ну ты хорош конечно, решил использовать меня в телеграме, предполагая '
            'что это тебя спасёт от чс за подписку на бота максима. хорошая попытка, '
            'но ты пососал, говноед. возвращайся в вк.'
        )
        vk.account.banUser(user_id=user['id'])
        return

    if files:
        file_info = max(
            filter(lambda f: f.file_size <= DOWNLOAD_LIMIT, files['files']),
            key=lambda f: f.file_size
        )
        message['attachments'] = [{'type': files['type'], files['type']: file_info.file_id}]

    log_incoming_message(message, 'T')

    search_result = pluginsystem.search(message['user_id'], message, user, None)
    if search_result:
        response, send_args = search_result

        if isinstance(response, tuple):
            answer = response[0]
            attachment = response[1]
        elif isinstance(response, dict):
            if response.get('sticker_id') == 163:
                tgbot.send_sticker(tg_message.chat.id, 'CAADAgADEQQAAkKvaQABJg2PGldzbJ0C')
                return

            answer = response.get('message', '')
            attachment = response.get('attachment', '')
        else:
            answer = response
            attachment = None

        if isinstance(attachment, str):
            attaches = re.findall(r'\b(([a-z]+)(-?\d+)_([a-z0-9]+))\b', attachment)
            photos = []
            objects = []
            for attach in attaches:
                if attach[1] == 'photo' and attach[2] == BOT_ID:
                    photos.append(attach[3])
                else:
                    objects.append(attach[0])

            aliases = []
            if photos:
                if send_args['protect']:
                    aliases.extend(photos)
                else:
                    with VkRequestsPool(vk_session) as pool:
                        for photo_id in photos:
                            pool.method(
                                'photos.delete',
                                {'photo_id': photo_id}
                            )
                            alias = database.pics.find_one({'id': int(photo_id)})
                            if alias:
                                aliases.append(alias['alias'])

            urls = []
            if aliases:
                urls.extend(['https://alfbot.xyz/pics/' + i for i in aliases])
            if objects:
                urls.extend(['https://vk.com/' + i for i in objects])

            answer = ((answer + '\n\n') if answer else '') + '\n'.join(urls)

        if not answer:
            answer = 'команда пока не поддерживается в телеграме'

        log_outcoming_message(message, answer)
        tgbot.send_message(tg_message.chat.id, answer)


def check_code(message):
    full_name = message.from_user.first_name
    if message.from_user.last_name is not None:
        full_name += ' ' + message.from_user.last_name
    code = database.codes.find_one_and_delete(
        {'code': message.text, 'name': full_name}
    )
    if not code:
        tgbot.send_message(message.chat.id, 'нет такого кода, уёбывай')
        return
    database.links.insert_one(
        {'vk': code['user_id'], 'tg': message.from_user.id}
    )
    tgbot.send_message(message.chat.id, 'добро пожаловать домой, дружище')


@tgbot.message_handler(
    commands=['start'],
    func=lambda m: m.chat.type == 'private' and
    database.links.find_one({'tg': m.from_user.id}) is None
)
def link_user(message):
    msg = tgbot.send_message(message.chat.id, 'получи код подтверждения через команду "альф телеграм" в вк и отправь его мне')
    tgbot.register_next_step_handler(msg, check_code)


def check_trigger(message):
    text = message.text or message.caption
    return text and (
        re.search(TRIGGER, text) or
        (message.chat.type == 'private' and not re.search(CASE_INSENSITIVE, text))
    )


@tgbot.message_handler(content_types=['photo'], func=check_trigger)
def photo_handler(message):
    message.text = message.text or message.caption
    files = {'type': 'photo', 'files': message.photo}
    telegram_responder(message, files)


@tgbot.message_handler(content_types=['text'], func=check_trigger)
def default_handler(message):
    reply = message.reply_to_message
    if reply:
        if reply.photo:
            message.photo = reply.photo
            photo_handler(message)
            return
        elif reply.text:
            message.text += ' ' + reply.text

    telegram_responder(message)

