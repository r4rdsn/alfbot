from config import *
from utils import pluginsystem
from utils.logger import logger, log_incoming_message, log_outcoming_message
import api
from db import database

import os
import re
import random
import requests
from pymongo import ReturnDocument
from pydub import AudioSegment
from speech_recognition import Recognizer, AudioFile, UnknownValueError, RequestError


BAD_WORDS = ['бля', 'fuck', 'пиздец', 'пидорский', 'заебался', 'лошара', 'трахнул', 'ёбаный', 'ублюдок', 'говном', 'пидарас', 'сраный', 'мудак', 'даун', 'гей', 'давалка', 'блядина', 'мудила', 'сука', 'заебал', 'заебали', 'пидор', 'говно', 'хуй', 'нахуй', 'блядь', 'ебаный', 'жопа', 'уёбок', 'пиздабол', 'пизда', 'ебать', 'выебали', 'ебал', 'шлюха', 'хуйня', 'трахну', 'выебал', 'ебанутый', 'выебу', 'хуесос']
BAD_WORDS.sort(key=len, reverse=True)

ALF_ALIASES = ['olx', 'alf', 'олх', 'alphard', 'alfred']


def voice_analyzer(event, chat_id):
    logger.debug("получено голосовое сообщение")

    handling_code = '''
    var message = API.messages.getById({"message_ids": %d}).items[0];
    message.title = API.messages.getConversationsById({"peer_ids": message.peer_id}).items[0].chat_settings.title;
    var user = API.users.get({"user_ids": message.from_id, "fields": "sex,city,bdate"})[0];
    var chat_id = %s;
    var target = 0;
    if (chat_id) {
        target = 2000000000+chat_id;
    }
    else {
        target = user.id;
    }
    API.messages.setActivity({"type": "typing", "peer_id": target});
    return [message, user, target];
    ''' % (event.message_id, str(chat_id) if chat_id is not None else "null")

    message, user, target = api.vk.execute(code=handling_code)

    if not user:
        return

    voice_url = message['attachments'][0]['doc']['preview']['audio_msg']['link_mp3']

    filename = 'utils/voices/voice_{}.mp3'.format(event.message_id)
    with open(filename, 'wb') as f:
        content = requests.get(voice_url).content
        f.write(content)

    # AudioSegment.converter = 'avconv'
    segment = AudioSegment.from_mp3(filename)
    os.remove(filename)

    if len(segment) > 20000:
        return

    voice = 'utils/voices/voice_{}.wav'.format(event.message_id)
    segment.export(voice, format='wav')
    recognizer = Recognizer()
    with AudioFile(voice) as v:
        audio = recognizer.record(v)
    os.remove(voice)

    try:
        recognized_text = recognizer.recognize_google(audio, language='ru-RU').lower()
        for word in BAD_WORDS:
            recognized_text = re.sub(r'\b' + word[0] + r'[*]' * (len(word) - 1), word, recognized_text)
        for alias in ALF_ALIASES:
            recognized_text = re.sub(r'\b' + alias + r'\b', 'альф', recognized_text)
        message['text'] = recognized_text

    except (UnknownValueError, RequestError):
        message['text'] = ''

    '''
    with open('stats.txt', 'a') as f:
        writer = csv.writer(f, delimiter='|', quotechar='/', quoting=csv.QUOTE_MINIMAL)
        writer.writerow([user['id'], user['sex'], user.get('bdate', '?'), len(segment), recognized_text, time()])
    '''

    message['body'] = message['text']
    del message['text']
    message['user_id'] = message['from_id']
    del message['from_id']
    if not message['attachments']:
         del message['attachments']

    log_incoming_message(message, 'V')

    if message["body"]:
        if not chat_id or re.search(TRIGGER, message["body"]):
            response, send_args = pluginsystem.search(target, message, user, chat_id)
            if response:
                answer = api.send(response, **send_args)
                sent, attaches = answer
            else:
                sent, attaches = "", ""
            if sent or attaches:
                log_outcoming_message(message, sent, attaches)

        # elif database.chats.find_one({'_id': chat_id, 'voice': True}):
        elif len(message['body'].split()) >= 10:
            voice_user = database.users.find_one_and_update(
                {"_id": user["id"]},
                {'$inc': {'voice_count': 1},
                 '$setOnInsert': {'voice': True}},
                returndocument=ReturnDocument.AFTER,
                upsert=True
            )
            voice_count = voice_user.get('voice_count', 1) if voice_user else 1
            sent, attaches = api.send('{} {} ты сказал{} "{}"{}{}'.format(
                user['first_name'], random.choice(['мне кажется', 'по моему', 'вроде']),
                ('' if user['sex'] == 2 else 'а'), message['body'],
                '\nо, судя по всему, тут зацензурен мат, который я ещё не знаю. отправь, пожалуйста, репорт о том, какое слово должно быть на нужном месте, и я пополню список своего децензорщика' if re.search(r'[а-яa-z]\*{1,}', message['body']) else '',
                '\nесли ты хочешь отключить распознавание своей речи, вводи "альф голос"' if (voice_count & (voice_count - 1)) == 0 and voice_count > 2 else ''
            ).lower(), to=target)
            log_outcoming_message(message, sent, attaches)
