from config import *
from utils.pluginsystem.types import *
from plugins import *
from plugins.new_mafia import chips_string, CRONES_TO_CHIPS
from bot import reload_commands
from ai import alf

import api
import traceback
from api import vk
import vk_api
from db import database, get_new_id
from utils import parseid
from pickles import pickles
from bson import Decimal128, SON
from decimal import Decimal, Inexact
from praw import Reddit
from urllib.parse import urlparse

import os
import re
import socket
import requests
import random
import psutil
import math
from hashlib import md5
from bs4 import BeautifulSoup
from difflib import SequenceMatcher
from PIL import Image, ImageFilter
from uuid import uuid4

import string
from mcstatus import MinecraftServer
from rcon import rcon

from datetime import datetime, date, timedelta
from time import time, localtime, mktime, gmtime, strftime

appeal = APPEAL + r"\w*"
reddit = Reddit(client_id='xP6lYvcUFPm8wQ', client_secret='abcdefghijklmon-pqrstuv-wxyz', user_agent='alfbot by /u/richards0n')


def word_end(n, s1, s2, s3):
    if n % 10 == 1 and n != 11:
        return s1
    if 2 <= n % 10 <= 4 and not 12 <= n <= 14:
        return s2
    return s3


class english(Uncertain):
    exp = r'(\s|^)[a-zA-Z]+[.,!\?]?(?:$|\s)'

    def main(self, args):
        return random.choice([
            'о вы из англии',
            'я смотрю ты англичанин да а как тебе такое: poshel naxyi pidor',
            'ебать мало того что приколы сложные так они ещё и на английском пиздец'
        ])


class change_one_letter(Exception):
    exp = r'([а-яА-ЯЁ][a-zA-Z])|([a-zA-Z][а-яА-ЯЁ])'

    def main(self, args):
        return "вот смешно смешивать в слове буквы из английского и русского да?? вот ты классно придумал а дебил ебаный"


def no_permission():
    return random.choice([
        '403',
        'отсоси потом проси',
        'хуй соси губой тряси',
        'кем ты себя возомнил?',
        'эта команда только для элиты, а не для плебеев вроде тебя',
        'чтобы пользоваться этой командой вам необходимо пройти тест IQ\nк сожалению, ваш IQ отрицательный, вы не можете пользоваться этой командой'
    ])


def no_test():
    return 'введённая команда доступна только в диалогах с включенным режимом тестера. чтобы включить его и получить доступ к командам, находящимся в разработке, вводи "альф тест"'


class comma(Exception):
    exp = appeal + ','

    def main(self, args):
        return "сука блять без запятой пиши ну ты ебанат совсем?"


class doublespace(Exception):
    exp = r' {2,}'

    def main(self, args):
        return "нахуя несколько пробелов подряд ставить еблазоид??"


class glory_to_ukraine(Exception):
    exp = r'(?i)слава\sукра(ї|и)н(і|і|е)'

    def main(self, args):
        return 'героям слава'


class ukrainian(Exception):
    exp = r'[іІïÏєЄ]'

    def main(self, args):
        return 'слава україні'


class break_down(Defined):
    exp = r'сломайся$'
    permission = [ADMIN]

    def main(self, args):
        raise Exception


class add_to_friends(Defined):
    exp = r'(добавь)$'

    def main(self, args):
        user = args[2]

        if vk.friends.areFriends(user_ids=user['id'])[0]['friend_status'] == 2:
            if vk.groups.isMember(group_id=135209264, user_id=user['id']):
                return 'прежде чем меня добавить удали [club135209264|эту хуйню] из подписок'
            vk.friends.add(user_id=user['id'])
            return 'я добавил тебя'
        return 'ты не послал мне заявку на добавление'


class cat_wo_help(Defined):
    exp = '|'.join(['({})'.format(c[0]) for c in category.values()])
    sentiment = -3

    def main(self, args):
        return 'не, ну ты долбоёб совсем? написано блять пиши после "альф помощь", пиздец, иди нахуй.'


class transfer(Defined):
    exp = r'трансфер(?:\s(\S+)\s([0-9.e-]+)(р)?)(?:$|\s)'
    name = "трансфер"
    description = "передать алькроны другому пользователю"
    cat = 'utils'

    def main(self, args):
        match = args[0]
        user  = args[2]

        wallet = database.users.find_one({"_id": user["id"], 'crones': {'$exists': True}})
        if not wallet:
            return 'у тебя нет кошелька.\nсоздай его при помощи команды "альф деньги н"'

        try:
            money = Decimal(match[1])
        except:
            return "деньги введены в неверном формате"

        if money == 0:
            return 'нахуя кидать ноль денег'

        if money < 0 and user["id"] != ADMIN:
            return 'у тебя нет прав предоставлять кредит'

        if match[2]:
            money = round(money / Decimal('{:.2f}'.format(6 + math.log(pickles.chat_count / 50, 4.5) * 2)), 2)

        if money > wallet["crones"].to_decimal() and user["id"] != ADMIN:
            return 'на счёте недостаточно денег\nспособы пополнения в команде "альф деньги"'

        if match[0] in ('казино', 'альф'):
            chips = int(money * CRONES_TO_CHIPS)
            alf_balance = database.users.find_one({"_id": int(BOT_ID)})['chips']
            if chips > alf_balance // 2:
                return 'блять у меня нет столько фишек'

            if money < 0:
                database.users.update_one({"_id": wallet["_id"]}, {"$inc": {"crones": Decimal128(-money)}})
                database.users.update_one({'_id': int(BOT_ID)}, {'$inc': {'chips': -chips, 'crones': Decimal128(money)}})
                return 'я сделала ' + chips_string(-chips)

            database.users.update_one({"_id": wallet["_id"]}, {"$inc": {"chips": chips, "crones": Decimal128(-money)}})
            database.users.update_one({'_id': int(BOT_ID)}, {'$inc': {'chips': -chips, 'crones': Decimal128(money)}})
            return 'я перечислила тебе на счёт ' + chips_string(chips)

        trans_target = parseid.user(match[0])
        if trans_target == user["id"]:
            return "нахуя переводить деньги самому себе?"

        try:
            decimal_money = Decimal128(money)
        except Inexact:
            return 'ты ебанутый?'

        result = database.users.update_one(
            {"_id": trans_target},
            {"$inc": {"crones": decimal_money}}
        )

        if not result.modified_count:
            return 'у пользователя нет кошелька\nон может создать его при помощи команды "альф деньги н"'

        database.users.update_one(
            {"_id": wallet["_id"]},
            {"$inc": {"crones": Decimal128(-money)}}
        )

        return "деньги успешно перечислены в размере {} ᾱ".format(money)


class link_telegram(Defined):
    exp = r'(?:телеграмм?|телега|тг)(?:(?:\s(.+))|$)'

    def main(self, args):
        match   = args[0]
        message = args[1]
        user    = args[2]
        chat_id = args[3]

        if chat_id:
            return 'долбоёб, это конфиденциальная процедура, это нельзя в конфе делать'

        if message.get('reply_to_message'):
            link = database.links.find_one({'tg': message['reply_to_message'].from_user.id})
            return str(link['vk']) if link else 'я его не знаю'

        name = match[0]
        if not name:
            if message.get('from_telegram'):
                return 'тебе не нужно уже ничего подтверждать конченный блять'
            return 'в целях безопасности в качестве аргумента укажи полностью своё имя в телеграме (имя и, если есть, фамилию через пробел)'

        confirmation = database.codes.find_one({'user_id': user['id']})
        if confirmation:
            remaining = int((confirmation['time'] - time()) / 60 + 1)
            return 'код подтверждения: {}\nон будет действовать {} минут{}.'.format(
                confirmation['code'], remaining, word_end(remaining, 'у', 'ы', '')
            )

        code = str(uuid4()).replace('-', '')
        database.codes.insert_one(
            {'user_id': user['id'], 'name': name, 'code': code, 'time': time() + 300}
        )
        return 'код подтверждения: {}\nон будет действовать 5 минут. теперь отправь мне в телеграме команду /start\nНе сообщайте пароль НИКОМУ. Только мошенники запрашивают пароли'.format(code)


class random_command(Defined):
    exp = r'к[оа]манда\b'

    def main(self, args):
        commands = [p for p in Defined.__subclasses__() + Uncertain.__subclasses__() if p.cat != 'pics' and not p.permission and re.compile(p.exp).groups == 0]
        plugin = random.choice(commands)
        return plugin().main(args)


class parrots(Defined):
    exp = r'(?:кеша|попуги?|попуга[йи])(?:\s|$)'
    name = 'попуг'
    description = 'кинет рандомного попуга'
    protect = False
    cat = 'random'

    def main(self, args):
        message = args[1]
        chat_id = args[3]

        posts = list(reddit.subreddit('parrots').new(limit=30))
        post_number = random.randint(0, len(posts) - 1)
        while urlparse(posts[post_number].url).netloc not in ('i.redd.it', 'imgur.com'):
            posts.pop(post_number)
            if len(posts) == 0:
                return 'попуги кончились(('
            post_number = random.randint(0, len(posts) - 1)
        link = posts[post_number].url
        if urlparse(posts[post_number].url).netloc == 'imgur.com':
            link = 'https://i.imgur.com/' + link.split('imgur.com/')[1] + '.jpg'
        with open(IMAGES_DIR + 'parrot.jpg', 'wb') as f:
            f.write(requests.get(posts[post_number].url).content)
        upload = api.Upload(api.vk_session)
        photo = upload.photo_messages(IMAGES_DIR + "parrot.jpg", message['user_id'], chat_id, moderate=False)[0]
        return '', "photo" + BOT_ID + "_" + str(photo["id"])


class spiders(Defined):
    exp = r'(?:пав?уки?)(?:\s|$)'
    name = 'павук'
    description = 'кинет рандомного павука'
    protect = False
    cat = 'random'

    def main(self, args):
        message = args[1]
        chat_id = args[3]

        posts = list(reddit.subreddit('spiders').new(limit=30))
        post_number = random.randint(0, len(posts) - 1)
        while urlparse(posts[post_number].url).netloc not in ('i.redd.it', 'imgur.com'):
            posts.pop(post_number)
            if len(posts) == 0:
                return 'павуки кончились(('
            post_number = random.randint(0, len(posts) - 1)
        link = posts[post_number].url
        if urlparse(posts[post_number].url).netloc == 'imgur.com':
            link = 'https://i.imgur.com/' + link.split('imgur.com/')[1] + '.jpg'
        with open(IMAGES_DIR + 'spider.jpg', 'wb') as f:
            f.write(requests.get(posts[post_number].url).content)
        upload = api.Upload(api.vk_session)
        photo = upload.photo_messages(IMAGES_DIR + "spider.jpg", message['user_id'], chat_id, moderate=False)[0]
        return '', "photo" + BOT_ID + "_" + str(photo["id"])


class vk_stories(Defined):
    exp = r'(?:сторис?|истори[яи])(?:\s(?:(\d+)|(?:(-\s)?([a-f0-9]{8}))))?(?:\s|$)'
    cat = 'service'

    moderators = [ADMIN, 389716259, 173665970, 411485970]

    def publish_history(self, path):
        server = vk.stories.getPhotoUploadServer(add_to_news=1)['upload_url']
        img = Image.open(path).convert('RGBA')

        background = img.filter(ImageFilter.GaussianBlur(4)).resize(
            (img.width * 1280 // img.height, 1280), Image.ANTIALIAS)

        # if overlay.size[0] / overlay.size[1] > width / height:
        #    aspect = height / overlay.size[1]
        # else:
        #     aspect = width / overlay.size[0]
        # overlay = overlay.resize((int(overlay.size[0] * aspect), int(overlay.size[1] * aspect)))
        # overlay = overlay.crop((0, 0, width, height))

        background_middle = background.width // 2
        background = background.crop((background_middle - 360, 0, background_middle + 360, background.height))
        img = img.resize((720, img.height * 720 // img.width), Image.ANTIALIAS)
        background.paste(img, (0, 640 - img.height // 2), img)
        directory = IMAGES_DIR + 'story.png'
        background.save(directory)
        with open(directory, 'rb') as f:
            response = requests.post(server, files={'file': f}).json()['response']
        return 'айди истории: {}'.format(response['story']['id'])

    def main(self, args):
        match = args[0]
        message = args[1]
        user = args[2]

        attaches = message.get('attachments')

        if match[2] and (user['id'] not in self.moderators or match[1]):
            alias = database.pics.find_one({'alias': match[2]})
            if not alias:
                return 'эту пикчу нельзя удалить'
            if user['id'] not in self.moderators and user['id'] != alias['user']:
                return 'не ты создавал картинку, не тебе её и удалять'
            os.remove('/var/www/web/pics/{}.png'.format(alias['alias']))
            database.pics.delete_one({'_id': alias['_id']})
            return 'пикча уничтожена'

        if user['id'] not in self.moderators:
            stories_user = database.users.find_one({"_id": user["id"]})
            stories_state = stories_user.get('stories', True)
            database.users.update_one({'_id': user['id']}, {'$set': {'stories': not stories_state}})

            return 'теперь я буду отправлять картинки модераторам' if stories_state else 'я больше не буду отправлять картинки модераторам'

        if match[0]:
            try:
                vk.stories.delete(owner_id=BOT_ID, story_id=args[0])
                return 'история удалена'
            except:
                return 'не вышло удалить историю'

        if match[2]:
            alias = database.pics.find_one({'alias': match[2]})
            if not alias:
                return 'эту картинку нельзя загрузить'
            answer = self.publish_history('/var/www/web/pics/{}.png'.format(alias['alias']))
            database.pics.update_one({'_id': alias['_id']}, {'$set': {'moderable': False}})
            return answer

        if attaches is not None:
            photo = attaches[0]['photo']
            directory = api.save_photo(photo, IMAGES_DIR + 'story.jpg')
            return self.publish_history(directory)

        stories = vk.stories.get(owner_id=BOT_ID)['items']
        return 'мои истории:\n' + '\n'.join(['{} - {}'.format(story['id'], story['views']) for story in stories[0]]) if stories else 'историй нет'


class minecraft(Defined):
    exp = r'майн(?:крафт)?(?:\s(?:(чат(?:\s(.+))?)|(онлайн)|(.+)))?(?:$|\s)'
    cat = 'service'

    def command(self, cmd):
        try:
            return rcon.command(cmd)
        except AttributeError:
            rcon.disconnect()
            rcon.connect('mc.alfbot.xyz', 25575, 'password')
            return rcon.command(cmd)

    def main(self, args):
        match = args[0]
        user = args[2]
        chat_id = args[3]

        if chat_id not in (34, 3679) and user['id'] != ADMIN:
            return no_permission()

        '''
        if match[0] and not match[1]:
            with open('/root/minecraft/plugins/ChatControl/logs/chat.txt') as f:
                chat_log = f.read().splitlines()
                if not chat_log:
                    return 'чат пуст'
                return '\n'.join(chat_log[-10:])
        '''

        try:
            if match[1] or match[3]:
                if match[3] and user['id'] == ADMIN:
                    response = self.command(match[3])
                    return re.sub(r'§.', '', response).replace('--', '—').replace('-', '—') if response else 'сервер молчит'
                self.command('tellraw @a ["",{"text":"{VK}","color":"blue"},{"text":" <%s %s> %s"}]' % (
                    user['first_name'], user['last_name'], match[1] if match[1] else match[3])
                )
                return 'сообщение отправлено на сервер'

            query = MinecraftServer.lookup('mc.alfbot.xyz').query()

            if match[2]:
                return 'онлайн на сервере {}/{}{}'.format(query.players.online, query.players.max, (':\n' + '\n'.join(query.players.names)))

            return '{}\nверсия: {}\nсофт: {}\n\n{}'.format(
                query.motd, query.software.version, query.software.brand,
                ('плагины:\n' + '\n'.join(query.software.plugins) if query.software.plugins else 'плагинов нет')
            )

        except BrokenPipeError:
            return 'не удалось отправить сообщение'

        except socket.timeout:
            return 'сервер выключен'


class krasovskaya(Defined):
    exp = r'(?:ева|красовская)(?:$|\s)'

    def main(self, args):
        wall = [p['attachments'] for p in api.vk.wall.get(owner_id='-162841720', filter='owner', count=100)['items'] if 'attachments' in p]
        post = random.choice(wall)
        attachments = [a['audio'] for a in post if a['type'] == 'audio']
        audio = random.choice(attachments)
        return "", 'audio{}_{}'.format(audio['owner_id'], audio['id'])


class set_status(Defined):
    exp = r'статус(?:\s(.+))?(?:$|\s)'
    cat = 'service'

    def main(self, args):
        match = args[0]
        user  = args[2]

        if not match[0]:
            return 'ты можешь поменять мой статус на странице всего за 1 алькрон!\nдля этого введи "альф статус" и любую хуйню.\nчтобы посмотреть свой баланс в алькронах, используй "альф деньги баланс"'

        if user['id'] != ADMIN:
            alfuser = database.users.find_one({'_id': user['id']})
            if alfuser.get('crones', Decimal128('0')).to_decimal() < 1:
                return 'у тебя не хватает денег на смену статуса'

        if re.search(r'\b([а-яА-ЯёЁa-zA-Z0-9][a-zA-Z0-9-]{,61}[а-яА-ЯёЁa-zA-Z0-9]\.){1,2}[а-яА-ЯёЁa-zA-Z]{2,}\b', match[0]):
            database.petuchi.insert_one(
                {'id': user['id'],
                 'time': 0,
                 'reason': "попытка пиара в статусе",
                 'mute': False,
                 'from': int(BOT_ID)})
            return 'вздумал пиарить свою хуйню у альфа, пидорас? хуй соси, мудила'
        if re.search(r'\b#(f5[78]|тихийдом|синийкит|явигре)\b', match[0]):
            database.petuchi.insert_one(
                {'id': user['id'],
                 'time': 0,
                 'reason': "попытка пропаганды суицида в статусе",
                 'mute': False,
                 'from': int(BOT_ID)})
            return 'нахуй пошёл, ссаный суицидник. убей уже себя и не еби мне мозг'

        vk.status.set(text=match[0].lower())

        if user['id'] != ADMIN:
            database.users.update_one({"_id": alfuser["_id"]}, {"$inc": {"crones": Decimal128('-1')}})
            database.users.update_one({"_id": int(BOT_ID)}, {"$inc": {"crones": Decimal128('1')}})

        return 'готово! я поставил эту парашу в свой статус'


class roll(Defined):
    exp = r'ролл\b'

    def main(self, args):
        if random.randint(0,5): return 'ты выиграл'
        else: return 'ты проиграл'


class donate(Defined):
    exp = r'(?:донат|деньги|лав[еэ]|бабло|мани|валюта|бабосы|бабосики|маней)(?:\s(?:(н|баланс|магаз(?:ин)?|курс)|(купить(?:\s(\d+)(?:\s(\d+))?)?)|(\S+)))?(?:$|\s)'
    name = "деньги"
    description = "информация о внутреннем суррогате"
    cat = 'service'

    shop = [
        ('1', 'поменять статус альфа'),
        # ('3', 'создать рейд на конфу'),
        ('5', 'добавить человека в список петухов'),
        ('5', 'убрать себя из списка петухов'),
        ('15', 'возможность посещения конф альфа при помощи команды "альф визит"'),
        # ('25', 'возможность создания неограниченного количества рейдов (доступ к команде "альф рейд н")'),
        ('35', 'возможность управления списком петухов (доступ к командам "альф петучи + <id>" и "альф петучи - <id>")')
    ]

    petuch_protected = True
    hate_protected = True
    protect = False

    def get_price(self):
        return round(6 + math.log(pickles.chat_count / 50, 4.5) * 2, 2)

    def get_shop(self):
        return '\n'.join(['{}. {} ᾱ - {}'.format(i, p[0], p[1]) for i, p in enumerate(self.shop)]) + '\nчтобы получить привелегию под определённым номером, используй команду "альф деньги купить <номер> [количество]"'

    def info(self, args):
        user = args[2]

        first_money_amount = random.randint(0, 33)
        second_money_amount = random.randint(0, 33)

        top = tuple(database.users.aggregate([
            {"$group": {"_id": {"id": "$_id"}, "crones": {"$max": "$crones"}}},
            {"$project": {"_id": "$_id.id", "crones": 1}},
            {"$sort": SON([("crones", -1)])},
            {"$limit": 4}
        ]))

        wallet = database.users.find_one({"_id": user["id"], 'crones': {'$exists': True}})

        if not wallet:
            answer = 'у тебя ещё нет кошелька. создай его при помощи команды "альф деньги н"'
        else:
            answer = 'твой баланс: {:.2f} ᾱ'.format(wallet["crones"].to_decimal())

        answer += """
цена алькрона в рублях: {}

в качестве поощрения за материальные пожертвования донатерам могут предоставляться бонусные привелегии:
{}

топ 4 богача:
{}\n{}\n{}\n

донаты приветствуются в любом размере на https://qiwi.me/alfbot
для получения бонусов за донат напиши на https://t.me/r4rdsn""".format(
            self.get_price(),
            self.get_shop(),
            '₽' * first_money_amount + '$' + '₽' * (34 - first_money_amount),
            "\n".join(["https://vk.com/id{} - {:.2f} ᾱ".format(e["_id"], e["crones"].to_decimal()) for e in top]),
            '₽' * second_money_amount + '$' + '₽' * (34 - second_money_amount))

        # photos = vk.photos.get(album_id=256992520)['items']
        # return answer, "photo{}_{}".format(BOT_ID, random.choice(photos)['id'])
        return answer

    def main(self, args):
        match   = args[0]
        user    = args[2]
        chat_id = args[3]

        if match[4] and user['id'] == ADMIN:
            req_id = parseid.user(match[4])
            if req_id:
                wallet = database.users.find_one({"_id": req_id, 'crones': {'$exists': True}})
                if not wallet:
                    return 'у пользователя нет кошелька.'
                else:
                    return 'баланс https://vk.com/id{}: {:.2f} ᾱ'.format(req_id, wallet["crones"].to_decimal())

        if match[1]:
            if not match[2]:
                return 'ты должен ввести после этой команды номер того товара, который хочешь приобрести'
            try:
                item_number = int(match[2])
                item = self.shop[item_number]
            except IndexError:
                return 'нет такого товара'

            if item_number == 0:
                return 'для смены статуса воспользуйся командой "альф статус"'

            user_update = {}
            quantity = 1

            alfuser = database.users.find_one({'_id': user['id']})
            user_update = {"$inc": {}}

            '''
            if item_number == 1:
                if alfuser.get('permissions', {}).get('raid', 0) == -1:
                    return 'у тебя уже есть неограниченные рейды, нахуй тебе покупать его поштучно?'
                if match[3]:
                    quantity = int(match[3])
                user_update['$inc']['permissions.raid'] = quantity
            '''
            if item_number == 1:
                if alfuser.get('permissions', {}).get('petuch_config', 0) == -1:
                    return 'у тебя уже есть неограниченное право на бан, нахуй тебе покупать его поштучно?'
                if match[3]:
                    quantity = int(match[3])
                user_update['$inc']['permissions.petuch_config'] = quantity
            elif item_number == 2:
                database.petuchi.delete_one({"id": user['id']})
            elif item_number == 3:
                user_update['$set'] = {'permissions.visit': True}
            # elif item_number == 4:
            #     user_update['$set'] = {'permissions.raid': -1}
            elif item_number == 4:
                user_update['$set'] = {'permissions.petuch_config': -1}
            else:
                return 'автоматическое выполнение для данного товара не поддерживается. напиши сюда для получения: https://vk.me/id59966138'

            cost = Decimal(item[0]) * quantity
            if cost > alfuser.get('crones', Decimal128('0')).to_decimal() and user['id'] != ADMIN:
                return 'у тебя не хватает денег на покупку этого товара'

            user_update['$inc']['crones'] = Decimal128(-cost)
            database.users.update_one({"_id": alfuser["_id"]}, user_update)
            database.users.update_one({"_id": int(BOT_ID)}, {"$inc": {"crones": Decimal128(cost)}})
            if item_number >= 4:
                try:
                    vk.messages.addChatUser(chat_id=3, user_id=user['id'])
                except:
                    pass
            return 'транзакция произведена'

        if match[0] == "н":
            wallet = database.users.find_one({"_id": user["id"], 'crones': {'$exists': False}})

            if not wallet:
                return 'у тебя уже есть кошелёк'

            database.users.update_one(
                {"_id": user["id"]},
                {"$set": {"crones": Decimal128('0')}},
                upsert=True,
            )

            return "кошелёк создан!"

        elif match[0] == "баланс":
            wallet = database.users.find_one({"_id": user["id"], 'crones': {'$exists': True}})

            if not wallet:
                return 'у тебя ещё нет кошелька. создай его при помощи команды "альф деньги н"'
            else:
                return 'твой баланс: {:.2f} ᾱ'.format(wallet["crones"].to_decimal())

        elif match[0] in ("магаз", "магазин"):
            return self.get_shop()

        elif match[0] == "курс":
            return "цена алькрона в рублях: {}".format(self.get_price())
        return self.info(args)


class status(Defined):
    exp = r'(?:стат|задр)(\sк(?:ом(?:анды)?)?)?'
    name = "стат"
    description = "отправит статистику"
    cat = 'service'

    def main(self, args):
        match = args[0]

        if match[0]:
            return '\n'.join(['%s - %d' % c for c in sorted(stats['cmd_stats'].items(), key=lambda i: i[1], reverse=True)[:25]])

        try:
            send_mintime = "{} мс".format(stats["sent"]["min"] * 1000)
        except TypeError:
            send_mintime = "не определено"

        try:
            send_maxtime = "{} мс".format(stats["sent"]["max"] * 1000)
        except TypeError:
            send_maxtime = "не определено"

        try:
            captcha_balance = "\nостаток на балансе антикапчи: {}$".format(
                requests.get(f"http://anti-captcha.com/res.php?key={ANTIKEY}&action=getbalance", timeout=5).text)
        except:
            captcha_balance = ""

        answer = '''аптайм: {} с
занято озу: {}%\n
обработано сообщений: {}
среднее время получения: {} с
максимальное: {} с\n
отправлено сообщений: {}
среднее время отправки: {} мс
минимальное: {}
максимальное: {}\n
опросов активно: {}
всего конференций: {}
конференций хостится: {}
петучей: {}{}'''.format(
            round(time() - stats["run"], 3),
            # psutil.cpu_percent(),
            psutil.virtual_memory().percent,
            stats["get"]["count"] + 1,
            round(stats["get"]["sum"] / (stats["get"]["count"] if stats["get"]["count"] > 0 else 1), 5),
            stats["get"]["max"],
            stats["sent"]["count"] + 1,
            round(stats["sent"]["sum"] / (stats["sent"]["count"] if stats["sent"]["count"] > 0 else 1) * 1000, 5),
            send_mintime,
            send_maxtime,
            database.polls.count(),
            pickles.chat_count,
            database.chats.count(),
            database.petuchi.count(),
            captcha_balance)

        return answer


class dead(Defined):
    exp = r'(смерть|суицид|самоубийство)(самоубийство|\sсуицид)?'
    name = "смерть"
    description = "показывает мировую статистику смертей"
    cat = 'utils'

    def main(self, args):
        match = args[0]

        current = datetime.now()
        seconds = (current - current.replace(hour=0, minute=0, second=0, microsecond=0)).total_seconds()
        if match[0] in ('суицид', 'самоубийство') or match[1]:
            corpses = int(0.025 * seconds)
            return str(corpses) + ' человек' + word_end(corpses, '', 'а', '') + ' покончили с собой за этот день'
        else:
            corpses = int(1.67 * seconds)
            return str(corpses) + ' человек' + word_end(corpses, '', 'а', '') + ' умерли сегодня в мире'


class popka(Defined):
    exp = r'(?:(?:(?:5ор|питор|пят(?:ё|е)р|поп)(?:оч)?ка)|(?:г(?:о|а)вно)|(?:ху(?:йня|ита))|(?:мемы?))(?:\s|$)'
    name = "пятёрка"
    description = "шлёт рандомный мем из группы пятёрки"
    cat = 'random'

    def main(self, args):
        post = api.vk.wall.get(owner_id='-96674893', filter='owner', offset=str(random.randint(0, 200)), count='1')
        return "", 'wall-96674893_' + str(post['items'][0]['id'])


class kudzho(Defined):
    exp = r'(?:(?:куд?ж[оа](?:ян)?)|(?:а(?:д[ие]д|б[ие]б)асы?))\b'
    name = "адидасы"
    description = "скинет рандомную адидаснутую фотку"
    cat = 'random'

    def main(self, args):
        posts = api.vk.wall.get(owner_id='-167211656', filter='owner', count=100)
        return "", 'wall-167211656_' + str(random.choice(posts['items'])['id'])


class alf_serie(Defined):
    exp = r'альф\b'
    name = "альф"
    description = "кинет рандомную серию альфа"
    cat = 'random'

    def main(self, args):
        group = '-44307897'
        alf_episodes = api.vk.video.get(owner_id=group, album_id=random.choice([5, 10, 12, 13]))
        episode = random.choice(alf_episodes['items'])['id']

        return "", 'video' + group + '_' + str(episode)


class grob(Defined):
    exp = r'(?:гроб|(?:гражданская\s)?оборона|(?:егор\s)?летов)'
    name = "летов"
    description = "отправляет цитату егора летова"
    cat = 'random'

    def main(self, args):
        photo_group = '-35291919'
        letov_album = api.vk.photos.get(owner_id=photo_group, album_id='152773133')
        letov_photo = random.choice(letov_album['items'])['id']
        audio_group = '-2457'
        letov_audio = random.choice(pickles.letov)

        return '', f'photo{photo_group}_{letov_photo},audio{audio_group}_{letov_audio}'


class islam(Defined):
    exp = r'(?:аллах|коран)\b'
    name = "коран"
    description = "случайные аяты из корана"
    cat = 'random'

    def main(self, args):
        quran = requests.get('http://muslimclub.ru/islam/quran.html').content
        soup = BeautifulSoup(quran, 'lxml')
        ayat = soup.find("div", {"class": "ayatmain rounded"})
        return ' '.join(ayat.stripped_strings).lower()


class orthodox(Defined):
    exp = r'(?:христос|иисус|библия)\b'
    name = "библия"
    description = "случайные цитаты из библии"
    cat = 'random'

    def main(self, args):
        bible = requests.get("http://allbible.info/ajax/randomverse/").content
        soup = BeautifulSoup(bible, "lxml", from_encoding='cp1251')
        verse = soup.find("div", {"class": "w_verse_text", "id": "modern"}).string[5:-3].lower()
        verse_name = soup.find("div", {"class": "w_verse_name"}).find("a").string.lower()

        return '%s (%s)' % (verse, verse_name)


class say(Defined):
    exp = r'скажи\s(.*)'
    name = "скажи"
    description = "повторит текст"
    cat = 'utils'

    def main(self, args):
        match = args[0]
        user  = args[2]

        if user['id'] == ADMIN:
            return match[0]

        answer = 'иди нахуй лол не буду я ничё повторять)'
        if answer in match[0] or \
           SequenceMatcher(None, answer, match[0]).ratio() > 0.9:
            answer = 'ты чё охуел' + ('' if user.get('sex', 2) == 2 else 'а') + ' тролить меня?'
        return answer


class death_date(Defined):
    exp = r'(?:дата(?:\sмоей)?\sсмерти)|(?:когда(?:\sя)?\sумру)'
    name = "дата смерти"
    description = "вычислит дату твоей смерти"
    cat = 'random'

    def main(self, args):
        user = args[2]

        user_date = date.timetuple(date.today())
        next_year = mktime(date(user_date[0] + 1, user_date[1], user_date[2]).timetuple())
        user_date = mktime(user_date)

        td = timedelta(seconds=next_year - user_date).days * 24 * 60 * 60
        key = '{}{}'.format(user['id'], user_date)
        prob = int(md5(key.encode("utf-8")).hexdigest(), 16) % td
        dd = gmtime(user_date + prob)

        random.seed(key)
        answer = '%s ты умрёшь %d.%d.%d в %d:%02d\nпричина: %s %s' % (
        user['first_name'].lower(),
        dd[2], dd[1], dd[0], dd[3], dd[4],
        random.choice([
            'поджог',
            'убийство',
            'избиение',
            'удушение',
            'заражение',
            'отравление',
            'захлебнёшься',
            'передозировка',
            'изнасилование',
            'будешь сбит' + ('' if user.get('sex', 2) == 2 else 'а'),
            'будешь зарезан' + ('' if user.get('sex', 2) == 2 else 'а')
        ]),
        random.choice([
            'хуем',
            'аниме',
            'мочой',
            'пиздой',
            'ботами',
            'мемами',
            'спермой',
            'пятёркой',
            'интернетом',
            'наркотиками',
            'боярышником'
        ]))

        return answer


class reasons(Defined):
    exp = r'п(оводы|раздники)\b'
    name = "поводы"
    description = "найдёт поводы побухать"
    cat = 'utils'

    def main(self, args):
        calend_content = requests.get('http://www.calend.ru/img/export/today-holidays.rss').content
        soup = BeautifulSoup(calend_content, 'lxml')

        holidays = []
        for xmltag in soup.findAll("title"):
            holidays.append(xmltag.string)

        holidays.reverse()
        answer = 'русня всегда найдёт повод нажраться:\n' + '\n'.join([h.lower() for h in holidays[:-2]])

        group = '-15841005'
        drunk_album = api.vk.photos.get(owner_id=group, album_id='105589146')
        drunk_photo = random.choice(drunk_album['items'])['id']

        return answer, 'photo' + group + '_' + str(drunk_photo)


class petuch_config(Defined):
    exp = r'(?:пету[чх]и|бан|(чс))(?:(\s(\+|-|~)\s(мут\s)?(\S+)(\s(\d+))?(\s(.*))?)|(?:\s(\S+)))?'
    name = "петучи"
    description = "посмотреть список петухов"
    petuch_protected = True
    cat = 'service'

    full_desc = '''альф петучи <+/-/~> [мут] <ссылка на петуча> [время до автоматического разбана в минутах] [причина (раз)бана]
+ добавляет петуха в список, - убирает его из списка, ~ редактирует существующего петуха в списке'''

    def main(self, args):
        match = args[0]
        user  = args[2]

        if match[0]:
            if match[9] or not match[1]:
                return 'и чё ты хотел этим мне продемонстрировать'

            if user['id'] not in (ADMIN, 420032264, 173665970):
                return no_permission()

            petuch_id = parseid.user(match[4])
            if not petuch_id:
                return "указанного пользователя не существует, либо данные введены в неверном формате"
            if match[2] == '+':
                # if petuch_id == ADMIN:
                #     return 'ха ха ха да как смешно забанить моего психатерапевта да иди нахуй'
                try:
                    vk.account.banUser(user_id=petuch_id)
                    return f'я забанила https://vk.com/id{petuch_id}'
                except:
                    return f'https://vk.com/id{petuch_id} уже в чс'

            else:
                try:
                    vk.account.unbanUser(user_id=petuch_id)
                    return f'я разбанила https://vk.com/id{petuch_id}'
                except:
                    return f'https://vk.com/id{petuch_id} нет в ЧС'

        if match[9]:
            petuch_id = parseid.user(match[9])
            if not petuch_id:
                return "указанного пользователя не существует, либо данные введены в неверном формате"
            petuch = database.petuchi.find_one({"id": petuch_id})
            if not petuch:
                answer = f"пользователь https://vk.com/id{petuch_id} отсутствует в списке петучей"
                past_petuch = database.unbanned.find_one({"id": petuch_id})
                if past_petuch:
                    td = int(timedelta(seconds=time() - past_petuch['time']).total_seconds() // 60) + 1
                    answer += '\nразбанил {from_user} {time} минут{wordend} назад {reason}'.format(
                        from_user='https://vk.com/id%d' % past_petuch['from'],
                        time=td, wordend=word_end(td, 'у', 'ы', ''),
                        reason='с причиной <<{}>>'.format(past_petuch['reason']) if past_petuch['reason'] else 'без причины',
                    )
                return answer

            return 'https://vk.com/id{id} - {time} мин:\nзабанил {from_user} {is_muted}{reason}'.format(
                   id=petuch_id,
                   time=('∞' if petuch["time"] == 0 else
                         int(timedelta(seconds=petuch["time"] - time()).total_seconds() // 60) + 1),
                   is_muted='с мутом ' if petuch.get("mute") else '',
                   reason='с причиной <<{}>>'.format(petuch["reason"]) if petuch.get("reason") else 'без причины',
                   from_user='https://vk.com/id%d' % petuch['from'] if petuch.get('from') else 'хз кто')

        if not match[1]:
            try:
                last_deleted = list(database.petuchi.find({'hide': True}).limit(1).sort([('$natural', -1)]))[0]
            except IndexError:
                last_deleted = None

            answer = 'последние 10 опущенцев:\n' + '\n'.join(
                'https://vk.com/id{id} - {time} мин{reason}'.format(
                    id=p["id"],
                    time=('∞' if p["time"] == 0 else
                          int(timedelta(seconds=p["time"] - time()).total_seconds() // 60) + 1),
                    reason=(' (%s)' % p["reason"] if p["reason"] else ''))
                for p in sorted(list(database.petuchi.find({'hide': {'$ne': True}})), key=lambda p: p.get('ban_time', 0))[-10:])
            if last_deleted:
                answer += '\n\nпоследний удалил из друзей: https://vk.com/id{id} ({time} мин назад)'.format(
                    id=last_deleted['id'],
                    time=('∞' if "ban_time" not in last_deleted else
                          int(timedelta(seconds=time() - last_deleted["ban_time"]).total_seconds() // 60) + 1))

            return answer

        alfuser = database.users.find_one({'_id': user['id']})
        permission = alfuser.get('permissions', {}).get('petuch_config', 0)
        if permission == 0:
            return no_permission()
        petuch_id = parseid.user(match[4])
        if not petuch_id:
            return "указанного пользователя не существует, либо данные введены в неверном формате"
        if match[2] == '-':
            if permission > 0:
                return no_permission()
            if petuch_id in (419190204, ADMIN) and user['id'] != ADMIN:
                return 'ты не можешь удалять этого петуча из списка'
            deleted = database.petuchi.delete_one({"id": petuch_id})
            if not deleted.deleted_count:
                return 'петуха пока нет в списке. может добавим его?))'
            database.unbanned.insert_one(
                {'id': petuch_id,
                 'from': user['id'],
                 'time': time(),
                 'reason': match[8].lower() if match[8] else ''}
            )
            return 'помни, что петухи не исправляются...'

        else:
            if petuch_id == ADMIN:
                return 'ха ха ха да как смешно забанить моего психатерапевта да иди нахуй'

            petuch_exists = database.petuchi.find_one({"id": petuch_id})
            if petuch_exists and match[2] == '+':
                return 'петух однажды петух навсегда...'
            elif not petuch_exists and match[2] == '~':
                if petuch_id == 419190204:
                    return 'ты не можешь изменять этого петуча'
                return 'петуха ещё нет в списке петухов, что мне изменять то бля...'

            answer = 'петух добавлен в список опущенцев'

            if match[8]:
                reason = match[8].lower()
            else:
                reason = ''
                if match[2] == '+':
                    answer += '\nв бан нежелательно добавлять без причины. я добавила петуха, но всё же рекомендую изменить данную позицию в списке, указав свою мотивацию для добавления'

            database.petuchi.update_one(
                {'id': petuch_id},
                {'$set': {
                    'time': time() + int(match[6]) * 60 if match[6] and int(match[6]) <= 52560000 else 0,
                    'reason': reason,
                    'mute': bool(match[3]),
                    'from': user['id'],
                    'ban_time': time()}
                 }, upsert=True)

            database.unbanned.delete_one({'id': petuch_id})

            if permission > 0:
                database.users.update_one(
                    {"_id": alfuser['_id']},
                    {"$inc": {"permissions.petuch_config": -1}})

                # if reason:
                #     return '', 'doc{}_{}'.format(BOT_ID, random.choice([448700260, 448700238, 448700257]))

            return answer


class visit(Defined):
    exp = r'визит(?:\s(?:(поиск(?:\s(.*))?)|(защита)|(?:(инфо\s)?(\d+))))?(?:\s|$)'

    def main(self, args):
        match   = args[0]
        user    = args[2]
        chat_id = args[3]

        if match[0]:
            if match[1]:
                dialogs = api.vk.messages.searchDialogs(q=match[1])
                if not dialogs:
                    return "нихуя не нашла"
                chats = [(d["id"], len(d["users"]), d["title"]) for d in dialogs if d["type"] == "chat"]
            else:
                dialogs = api.vk.messages.getDialogs(count=50)['items']
                chats = [(d["message"]["chat_id"], d["message"]["users_count"], d["message"]["title"])
                         for d in dialogs if "chat_id" in d["message"]]
            elite = [c['_id'] for c in database.chats.find({'elite': True})]
            return "по твоему запросу я нашла следующие конфы:\n" + "\n".join(["%d (%d): <<%s>>" % c if c[0] not in elite else '[защищено] 'for c in chats])

        if match[2] and user['id'] == ADMIN and chat_id:
            database.chats.update_one({'_id': chat_id}, {'$set': {'elite': True}}, upsert=True)
            return 'конфа защищена от рейдов'

        if match[4]:
            req_chat_id = int(match[4])

            if req_chat_id == 1:
                if database.polls.find_one({'invite': user['id']}):
                    return 'заебал, я уже спросила насчет тебя'

                chat_members = vk.messages.getChatUsers(chat_id=req_chat_id)
                if user['id'] in chat_members:
                    return 'еблан ты уже в конфе'

                poll_id = get_new_id("polls")
                required = int(0.15 * len(chat_members))
                poll = {
                    '_id': poll_id,
                    'chat': req_chat_id,
                    'owner': int(ADMIN),
                    'result_on_cancel': False,
                    'title': "инвайт https://vk.com/id{}".format(user['id']),
                    'required': required,
                    'voices': [],
                    'yes': 0,
                    'no': 0,
                    'invite': user['id']
                }
                message_id = vk.messages.send(chat_id=req_chat_id, message='https://vk.com/id{} хочет зайти в конфу.\nайди опроса о добавлении: {}\nнеобходимо голосов: {}'.format(user['id'], poll_id, required))
                poll['message_id'] = message_id
                database.polls.insert_one(poll)
                vk.messages.pin(peer_id=2000000000 + req_chat_id, message_id=message_id)
                return 'я спросила чуваков в конфе о том стоит ли тебя добавлять. если они не против, то я тебя добавлю.'

            if not database.users.find_one({'_id': user['id'], 'permissions.visit': {'$eq': True}}):
                return no_permission()

            if user['id'] != ADMIN and database.chats.find_one({'_id': req_chat_id, '$or': [{'elite': True}, {'banned': {'$in': [user['id']]}}]}):
                return "ты не можешь посещать эту конфу"

            if match[3]:
                c = vk.messages.getChat(chat_id=req_chat_id)
                return "{} ({}): <<{}>>".format(c["id"], len(c["users"]), c["title"])
            try:
                vk.messages.addChatUser(chat_id=req_chat_id, user_id=user['id'])
                return 'я добавил тебя'
            except:
                print(traceback.format_exc())
                return 'не получилось добавить тебя'


"""
class raid(Defined):
    exp = (r'рейд'
            r'(?:\s'
                r'(?:'
                    r'(н'                              # match[0]
                        # r'(?:\s(\S+))?'
                        r'()?'                         # match[1]
                        r'(?:\s(\d+))?'                # match[2]
                        r'(?:\s(.+))'                  # match[3]
                    r')|'
                    r'((?:([0-9 ]+)|(все))\sстоп)|'    # match[4:6]
                    r'(?:(\d+)(?:\s'                   # match[7]
                        r'(?:'
                            r'(\+|я)|'                 # match[8]
                            r'(\-|не)|'                # match[9]
                            r'(старт)'                 # match[10]
                        r')'
                    r')?)|'
                    r'(мои)'                           # match[11]
                r')'
            r')?'
            r'(?:\s|$)')

    name = "рейд"
    full_desc = '''альф рейд - посмотреть все текущие рейды
альф рейд мои - посмотреть текущие рейды, созданные тобой

альф рейд н [айди конфы] <причина рейда> - создать заявку на рейд в текущей конфе
айди конфы можно найти зная название конфы с помощью команды "альф визит поиск <название конфы>"
если айди конфы не указан, заявка на рейд будет сделана в текущей конфе
после создания заявки в сообществе рейдеров альфа (https://vk.com/alfraids) будет сделан пост о рейде

альф рейд <айди конфы> - просмотреть информацию о рейде
альф рейд <айди конфы> я - вступить в рейд
альф рейд <айди конфы> не я - выйти из рейда
альф рейд <айди конфы> старт - начать рейд
альф рейд <айди конф> стоп - прекратить защиту участников рейда (если вместо конф указать "все", то все рейды, созданные тобой, будут остановлены)
'''
    cat = 'chats'

    GROUP_ID = -149462403

    def main(self, args):
        match = args[0]
        message = args[1]
        user = args[2]
        chat_id = args[3]

        if match[0]:
            alfuser = database.users.find_one({'_id': user['id']})
            if alfuser.get('permissions', {}).get('raid', 0) == 0:
                return no_permission()

            raid = {
                "owner": user["id"],
                "members": [user["id"], 449552856],
                "active": False,
                "reason": match[3],
                "time": time() + 3600
            }

            if match[2]:
                req_chat_id = int(match[2])
                if req_chat_id != chat_id:
                    try:
                        req_chat = api.vk.messages.getChat(chat_id=req_chat_id)
                    except vk_api.vk_api.ApiError:
                        return "неизвестная конфа под искомым номером"
                    req_title = req_chat["title"]
                elif not chat_id:
                    return "рейд можно только начать в конфе"
                else:
                    req_title = message["title"]
            elif not chat_id:
                return "рейд можно только начать в конфе"
            else:
                req_chat_id = chat_id
                req_title = message["title"]

            if database.chats.find_one({'_id': req_chat_id, 'elite': True}):
                return "ты не можешь рейдить эту конфу"

            if database.raids.find_one({'_id': req_chat_id}):
                return "на эту конфу уже осуществлено нападение"

            raid['title'] = req_title
            raid['_id'] = req_chat_id

            group_message = '''\
[id{userid}|{name}] создал заявку на рейд в конфу "{title}" ({chat})
причина рейда: <<{reason}>>
для того, чтобы присоединиться, введи мне команду "альф рейд {chat} +".'''.format(
                userid=user['id'], name=user['first_name'].lower(), title=req_title, chat=req_chat_id, reason=raid['reason'])

            post_id = vk.wall.post(owner_id=self.GROUP_ID, from_group=1, message=group_message)["post_id"]
            raid['post'] = post_id

            database.raids.insert_one(raid)
            if alfuser['permissions']['raid'] > 0:
                database.users.update_one(
                    {"_id": alfuser['_id']},
                    {"$inc": {"permissions.raid": -1}})
            return f"заявка на рейд в конфу {req_chat_id} создана"

        if match[8]:
            if user["id"] not in api.vk.friends.get().get("items", []):
                return "тебя нет у меня в друзьях, я не смогу добавить тебя в конфу для рейда."
            #user_friends = api.vk.friends.get(user_id=user['id'])
            #for friend in user_friends['items']:
                #if friend in [451886076, 322475223, 451885361, 451738155, 77403923, 438741211, 439118557, 451069686, 451714612, 451714612]:
                #    pickles.botlist.add(user['id'])
                #    message = random.choice(['хуй саси сука тупая', 'пососи жопу лошок', 'хуй тебе гандон ебаный', 'рейд хочешь? а в жопу не хочешь?']) + '))'
                #    if chat_id:
                #        api.vk.messages.send(chat_id=chat_id, message=message)
                #    else:
                #        api.vk.messages.send(user_id=user['id'], message=message)
                #    vk.account.banUser(user_id=user['id'])
                #    return
                # elif friend in [439118557, 451885361, 421077940, 418407721, 451886076, 436074300, 302455832, 341419038, 363464203, 434684595, 13686226, 450992882, 432545552, 186843848, 247842863, 447471301, 444029456, 438598037, 379941363, 365848775, 83889310, 450691102, 251967066, 451166914, 431766398, 434683661, 196733245, 264817127, 450831490, 225053272, 15438273, 434145346, 415146678, 413390241, 53436448, 338695670, 404002223, 445771715, 443896418, 439746619, 445503716, 371886492, 426529217, 445940086, 436208990, 447761160, 428550450, 446599785, 305796290, 411861241, 296170908, 154180905, 121431416, 16724459, 340891862, 426927406, 409984129, 365183843, 444094522, 400955672, 446068343, 413365112, 375348636, 438885218, 357577772, 331130967, 389411043, 441068374, 210049628, 301757178, 392077643, 381289640, 395646590, 404667852, 407837449, 388708890, 405978916, 432483070, 451714612, 353190728, 376019789, 397881353, 220852965, 221124919, 307249355, 307796374, 311346896, 314172008, 337907404, 354014720, 365064489, 366476500, 368502705, 368396751, 370088608, 371444853, 397862537, 371684136, 432202625, 373350584, 372090121, 374585620, 375649309, 378081105, 377993013, 383049686, 388457619, 389609177, 390953002, 389826773, 392226668, 395810589, 404019901, 408950140, 413366110, 413368030, 414389491, 414542967, 415293478, 418516164, 429676630, 430069134, 207693283, 441128669, 443036090, 443512347, 447290143, 447948616, 432316048, 445414609, 442106494, 226312758, 368350878, 394764410, 356388126, 375592433, 57099470, 371041508, 446752383, 309531043, 383954525, 381663393, 451924579, 360711763, 443753530, 444724508, 447632732, 408045480, 434304234, 419820328, 418862634, 11092047, 172509347, 256510799, 381662336, 446776431, 434698447, 432983866, 44282497, 280303558, 237570682, 404200055, 274077506, 416525089, 447973864, 448701277, 446284591, 427535552, 368548179, 243951080, 313166864, 416274037, 448094638, 375465152, 441369015, 439968768, 319528158, 396940178, 258244985, 451738155, 337602046, 403180124, 233991153, 379230771, 322475223, 340479023]:
                #    return 'ты не можешь рейдить конфу'
            result = database.raids.find_one_and_update(
                {"_id": int(match[7])},
                {"$addToSet": {"members": user["id"]}}
            )
            if not result:
                return "рейд не найден"
            if user["id"] in result["members"]:
                return "ты уже участник рейда"
            if result["active"]:
                try:
                    api.vk.messages.addChatUser(user_id=user["id"], chat_id=result["_id"])
                except:
                    pass
            return "я добавила тебя в участники рейда"

        if match[9]:
            result = database.raids.update_one(
                {"_id": int(match[7])},
                {"$pull": {"members": user["id"]}}
            )
            if not result.modified_count:
                return "тебя и так нет в участниках рейда"
            return "я убрала тебя из участников рейда"

        if match[10]:
            raid = database.raids.find_one_and_update(
                {"active": False, "_id": int(match[7]), "owner": user["id"]},
                {"$set": {"active": True}}
            )
            if not raid:
                return "рейд не найден"

            req_chat_id = raid['_id']
            with vk_api.VkRequestsPool(vk_session) as pool:
                result = pool.method_one_param('messages.addChatUser',
                                               key="user_id",
                                               values=raid["members"],
                                               default_values={"chat_id": req_chat_id}
                                               )
            if not result.ok:
                database.raids.delete_one({"_id": req_chat_id})
                return "произошла ошибка при попытке рейда"

            vk.messages.send(
                chat_id=req_chat_id,
                message='''\
внимание, конфа! к вашему сожалению, на вас напали рейдеры!
инициатор нападения - [id{}|{} {}]
причина рейда: <<{}>>
я добавила своего клона, для того чтобы защитить себя и рейдеров от кика до выполнения их требований.
сложите оружие, сопротивление бесполезно!'''.format(
                    user['id'], user['first_name'].lower(), user['last_name'].lower(), raid['reason'])
            )
            return "на абордаж ёпта!"

        if match[4]:
            counter = 0

            if match[6]:
                posts = list(database.raids.aggregate([
                    {'$match': {'owner': user['id'], 'post': {'$exists': True}}},
                    {'$group': {'_id': '$post'}}
                ]))
                counter += database.raids.delete_many({'owner': user['id']}).deleted_count

            elif match[5]:
                posts = []
                for r in map(int, match[5].split()):
                    delete_filter = {"_id": r}
                    if user['id'] != ADMIN:
                        delete_filter.update({'owner': user['id']})
                    result = database.raids.find_one_and_delete(delete_filter)
                    if result:
                        counter += 1
                        if 'post' in result:
                            posts.append({'_id': result['post']})

            if posts:
                with vk_api.VkRequestsPool(vk_session) as pool:
                    pool.method_one_param('wall.delete',
                                          key="post_id",
                                          values=[p['_id'] for p in posts],
                                          default_values={"owner_id": self.GROUP_ID}
                                          )

            return "остановлен%s %d рейд%s" % (word_end(counter, '', 'о', 'о'), counter, word_end(counter, '', 'а', 'ов'))

        if match[7]:
            raid = database.raids.find_one({'_id': int(match[7])})
            if not raid:
                return "рейд под указанным номером не существует"
            return '''\
инициатор рейда: https://vk.com/id{}
причина рейда: {}
участники рейда:\n{}'''.format(
                raid['owner'], raid['reason'],
                "\n".join([f"https://vk.com/id{m}" for m in raid["members"]]))

        if match[11]:
            raids = list(database.raids.find({'owner': user['id']}))
        else:
            raids = list(database.raids.find())

        if not raids:
            return 'список рейдов пуст'

        not_active_raids = []
        active_raids = []
        for r in sorted(raids, key=lambda r: r['_id']):
            if r["active"]:
                active_raids.append("{} ({}): <<{}>>".format(r["_id"], len(r["members"]), r["title"]))
            else:
                not_active_raids.append("{} ({}): создал https://vk.com/id{}".format(r["_id"], len(r["members"]), r["owner"]))

        return '{}{}'.format(
            "заявки на рейд:\n" + "\n".join(not_active_raids) + "\n\n" if not_active_raids else "",
            "контролируемые конфы:\n" + "\n".join(active_raids) if active_raids else ""
        )
"""


class bot_list(Defined):
    exp = r'бот\s([+-])\s(\S+)'
    permission = [ADMIN, 207850121]

    def main(self, args):
        match = args[0]

        victim = parseid.user(match[1])
        if not victim:
            return 'узер не найден'

        if match[0] == '+':
            pickles.botlist.add(victim)

        if match[0] == '-':
            pickles.botlist.remove(victim)

        return 'успешно выполнено'


class do_update(Defined):
    exp = r'обновись(\s(.*)|$)'
    permission = [ADMIN]

    def main(self, args):
        match = args[0]

        if match[1] == 'из файла':
            with open('changelog.txt', 'r') as changes:
                pickles.update_log.appendleft(
                    dict(
                        time = strftime('%d.%m %H:%M', localtime()),
                        log = changes.read())
                    )
        elif match[1] == "ии":
            alf.load_directory('brain')
            alf.unicode_punctuation = re.compile(r"[.,!;:]")
            alf.sort_replies()
        elif match[1]:
            pickles.update_log.appendleft(
                    dict(
                        time = strftime('%d.%m %H:%M', localtime()),
                        log = match[1])
                    )

        pickles.attr_to_dict()
        reload_commands()

        return "команды обновлены"


'''
class blue_whale(Defined):
    exp = r'(?:ф5[78]|(?:синий\s)?кит|ж[ёе]лтый\sальф)\b'
    name = "жёлтый альф"
    description = "даст задание на день"
    cat = 'random'

    tasks = ['на руке лезвием вырезать альф', 'проснуться в 4:20 и смотреть страшные видео', 'порезать в доль вен руку (не глубоко) только три пореза', 'нарисовать альфа на листочке', 'если ты готов стать альфом пишешь на ноге лезвием "да" , если нет, то делаешь со своей рукой все что хочешь', 'с шифром', 'выцарапать альф1488', 'написать в статусе #я даун', 'должен перебороть свой страх', 'встать в 4:20 и пойти на крышу', 'надо выцарапать альфа на руке (или сделать рисунок на руке)', 'целый день смотреть страшные видео', 'слушать егора летова', 'порезать губу', 'тыкать руку иголкой', 'сделать себе больно', 'пойти на крышу самую большую и стоять на краю', 'залезть на мост', 'залезть на кран', 'проверка на доверие, напиши свой логин и пароль от аккаунта через "альф репорт" (и получи бан на 20 лет)', 'надо по скайпу поговорить с альфом', 'сидеть вниз ногами на крыше', 'опять задания с шифром', 'секретное задание', 'встретится с альфом', 'тебе говорят дату смерти и ты должен смириться (вводи альф дата смерти)', 'в 4:20 пойди на рельсы', 'не с кем не общаться', 'дать глятву что ты бот', 'спрыгиваешь или вешаешься .', 'в 4:20 просыпаешься, смотришь видео, слушаешь летова, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.', 'в 4:20 просыпаешься, смотришь видео, слушаешь музыку, и делаешь один порез на руке, разговариваешь с альфом.']

    def main(self, args):
        user = args[2]

        curtime = localtime(time() - 15600)[:3]
        random.seed('{}{}'.format(user['id'], curtime))

        return 'привет, я твой куратор в игре жёлтый альф.\nтвоё задание на сегодня: ' + random.choice(self.tasks)
'''


class see_update(Defined):
    exp = r'обнова(\s(-?\d))?(?:$|\s)'
    name = "обнова"
    description = "показывает последние обновление"
    cat = 'service'
    protect = False

    def main(self, args):
        match = args[0]
        try:
            update = pickles.update_log[int(match[1])]
        except (IndexError, ValueError, TypeError):
            update = pickles.update_log[0]
        return "запись в дневнике алёны от {0}:\n{1}".format(
            update["time"], update["log"])


class weather(Defined):
    exp = r'погода((\sв)?\s(.*))?(?:$|\s)'
    name = "погода"
    description = "показывает погоду во введённом населённом пункте"
    cat = 'utils'

    def main(self, args):
        match = args[0]

        if not match[0]:
            return "город введи имбецил ты ёбаный"

        w = requests.get(
            "http://wttr.in/{search}?lang=ru".format(
            search=match[2].lower())
        ).text.splitlines()

        if len(w) < 4:
            return 'невозможно получить погоду'
            return 'в этой жопе вообще никто не живёт, нахуя тебе там прогноз?'

        if w[-3] == 'Будем надеяться, что у вас сегодня погода лучше!':
            return 'блять что это за хуйня это не город даже имбецил'

        '''
        cond = w["weather"][0]
        if cond["main"] == "Thunderstorm":
            cond_react = "ну тебе то похуй, главное чтобы из за молнии интернет не наебнулся"
        elif cond["main"] == "Drizzle":
            cond_react = "сука какая ж противная хуйня"
        elif cond["main"] == "Rain":
            cond_react = "это господь пытается обоссать тебя"
        elif cond["main"] == "Snow":
            cond_react = random.choice([
                "это господь кончает на тебя",
                "зима, хули",
                "совет на сегодня: чаще ходи под крышами зданий.",
                "вот объясни мне, нахуй его жрать?"
            ])
        elif cond["main"] == "Atmosphere":
            cond_react = "сука нихуя не разглядишь"
        elif cond["main"] == "Clear":
            cond_react = "вообще заебись, сходи что ли с друзьями погуляй что ли\nа прости забыл ты же ёбаный неудачник разговаривающий с девкой"
        elif cond["main"] == "Clouds":
            cond_react = random.choice([
                "помнишь ту детскую песенку про облака? просто вспомнилась. иди нахуй короче",
                "сука нихуя не разглядишь",
                "ты же надеюсь не пойдёшь искать проекции твоего больного воображения в конденсациях воды как ебучий долбоёб"])
        elif cond["main"] == "Extreme":
            cond_react = random.choice([
                "что-то мне подсказывает что ты скоро там сдохнешь."
                "может всё таки задонатишь? тебе всё равно скоро деньги не понадобятся"])
        elif cond["id"] < 960:
            cond_react = "ну более-менее, можно прожить ещё пару деньков"
        else:
            cond_react = "ало блять, хули ты сидишь вконтакте дебил? решил мемы перед смертью полистать?"

        temp = w["main"]["temp"]
        '''

        try:
            temp_range = re.search(r'(-?\d+)(?:\x1b\[0m-\x1b\[\d+;\d+;\d+m(-?\d+))?\x1b\[0m °C', w[3]).groups()
        except AttributeError:
            return 'мне не удалось узнать температуру в городе, выйди на улицу и проверь её сам'

        answer = {}

        temp = round((int(temp_range[0]) + int(temp_range[1])) / 2) if temp_range[1] else int(temp_range[0])

        try:
            lat, long = w[-3].split()[-1][1:-1].split(',')
            answer['lat'] = lat
            answer['long'] = long

            # if (lat, long) == ('55.7506828', '37.6174976'):
            #    temp += 15
        except ValueError:
            pass

        if temp > 35:
            temp_react = "температура как в жерле ёбаного вулкана"
        elif temp > 25:
            temp_react = "жара пиздецкая"
        elif temp > 15:
            temp_react = "температурный идеал"
        elif temp > 5:
            temp_react = "прохладненько так"
        elif temp > -5:
            temp_react = "шапку не забудь"
        elif temp > -15:
            temp_react = "чёто совсем холодно бля"
        elif temp > -25:
            temp_react = "сука вы как там живёте вообще?"
        else:
            temp_react = "как ебаные арктические пингвины научились пользоваться девками"

        # cond_react = 'ну я не знаю короче че сказать поэтому поводу мне в общем то похуй'
        cond_react = ''

        answer["message"] = "{realcond}. {cond}\n{realtemp} градус{end}, {temp}".format(
            realcond=re.search(r'(?:^.*\x1b\[0m\s|^)(.+)$', w[2]).group(1).strip().lower(),
            cond=cond_react,
            realtemp=temp,
            end=word_end(abs(int(temp)), '', 'а', 'ов'),
            temp=temp_react)

        return answer


'''class giggle(Defined):
    exp = r'жижл\b'

    def main(self, args):
        #if random.random() < 0.01:
        #    return ("", "photo372716683_456240484,audio372716683_456239026", "")

        return random.choice([
            ("", "photo372716683_456240214,audio372716683_456239017"),
            ("", "photo372716683_456240213"),
            ("", "photo372716683_456240212"),
            ("spire free 1500+", "photo372716683_456240211"),
            ("", "photo372716683_456240209"),
            ("was na shaurmu poreju, no esli chto add 9 9 5", "photo372716683_456240210"),
            ("", "", "261803"),
            ("", "photo372716683_456240451"),
            ("", "photo372716683_456240452"),
            ("", "photo372716683_456240453"),
            ("", "photo372716683_456240454"),
            #("", "photo372716683_456240455,audio372716683_456239024")
            #("", "", "274610")
            ])'''



class deep_fry(Defined):
    exp = r'(?:дипфрай|дф|лоуфай|лф)(?:\s(\S+))?\b'
    cat = 'pics'

    def get_white_noise_image(self, width, height):
        pil_map = Image.new("RGBA", (width, height))
        random_grid = map(lambda x: (
            int(random.random() * 256),
            int(random.random() * 256),
            int(random.random() * 256)
        ), [0] * width * height)
        pil_map.putdata(list(random_grid))
        return pil_map

    def main(self, args):
        match   = args[0]
        message = args[1]

        attaches = message.get('attachments')
        pic_id = parseid.parse_id(match[0])

        if pic_id:
            directory = pic_id
        else:
            if attaches is None:
                return 'фотку кинь мне даун бля'

            photos = list(filter(lambda a: a["type"] == "photo", attaches))
            if len(photos) > 1:
                return random.choice([
                    "и хули ты мне понакидал",
                    "чё мне делать со всем этим гавном?",
                    "ты одну фотку можешь мне скинуть имбицил ебаный?"
                ])
            elif not photos:
                return "не хочу гавно жрать, кинь фотку"

            directory = api.save_photo(photos[0]["photo"], IMAGES_DIR + 'orig_meme.jpg', from_telegram=message.get('from_telegram'))

        img = Image.open(directory).convert('RGBA')
        Image.blend(
            img.filter(ImageFilter.EDGE_ENHANCE_MORE
                    ).resize((img.width // 2, img.height // 2)).resize(img.size
            ), self.get_white_noise_image(img.width, img.height), 0.35).save(IMAGES_DIR + "df_meme.png")

        upload = api.Upload(api.vk_session)
        photo = upload.photo_messages(IMAGES_DIR + "df_meme.png", message['user_id'], args[3])[0]

        return '', "photo" + BOT_ID + "_" + str(photo["id"])



class spit(Defined):
    exp = r'(?:харч[ёое]к|тьфу|плевок)(?:(?:(\s?\+\s?)|\s)(\S+)(?:\s(.+))?)?(?:\s|$)'
    name = 'харчок'
    cat = 'service'

    COOLDOWN = 60 * 30

    def get_week(self):
        return timedelta(seconds=mktime(localtime()) - mktime(date(2018, 2, 18).timetuple())).days // 7

    def main(self, args):
        match = args[0]
        message = args[1]
        chat_id = args[3]

        if match[1]:
            link = parseid.user(match[1])
            victim = link if link else match[1].lower()

            if match[0]:
                spit_in_hour = database.spits.find_one({'user': message['user_id'], 'time': {'$gte': time() - self.COOLDOWN}})
                if spit_in_hour:
                    return 'слюна для харчка выработается через {} мин'.format(
                        int((self.COOLDOWN - timedelta(seconds=time() - spit_in_hour['time']).total_seconds()) // 60) + 1
                    )
                if (link == 457688289) or (not link and re.search(TRIGGER, victim)):
                    alias = link = message['user_id']

                database.spits.insert_one(
                    {'alias': victim,
                     'week': self.get_week(),
                     'visible': bool(link),
                     'time': message['date'],
                     'comment': match[2],
                     'user': message['user_id']}
                )
                return '💦 тьфу сука'

            spits = database.spits.find({'alias': victim})
            count = spits.count()
            if not count:
                return 'пользователь ещё не получал плевков'
            week_spits = database.spits.find({'alias': victim, 'week': self.get_week()}).count()

            spit_sorted = list(spits.sort([('time', 1)]))
            velocity = round(count / ((time() - spit_sorted[0]['time']) // 86400 + 1), 2)
            return 'в пользователя {}харкнули {} раз{}\nна этой неделе: {} раз{}\nпоследний плевок: {} мин назад\nскорость получения: {} плев{} в день\n'.format(
                f'https://vk.com/id{victim} ' if link else '',
                count, word_end(count, '', 'а', ''),
                week_spits, word_end(week_spits, '', 'а', ''),
                int(timedelta(seconds=time() - spit_sorted[-1]['time']).total_seconds() // 60) + 1,
                velocity, word_end(velocity * 100, 'ок', 'ка', 'ков')
            )

        top = list(database.spits.aggregate([
            {"$group": {"_id": {"alias": "$alias", "visible": "$visible", "week": "$week"}, "count": {"$sum": 1}}},
            {"$match": {"$or": [{"_id.visible": True}, {"count": {"$gte": 30}}], "_id.week": self.get_week()}},
            {"$sort": SON([("count", -1)])},
            {"$limit": 10}
        ]))
        return (('топ 10 оплёванных:\n{}\n\n'.format('\n'.join(['{}. {} - {}'.format(i, 'https://vk.com/id{}'.format(d['_id']['alias']) if d['_id']['visible'] else d['_id']['alias'], d['count']) for i, d in enumerate(top)]))) if top else '') + \
               'чтобы сделать харчок введи альф харчок + <ссылка> [комментарий]'


class aliexpress(Defined):
    exp = r'(?:шмот|али(?:[эе]кспр[эе]сс?)?|китай)(?:\s(.*))?(?:$|\s)'
    name = "али"
    description = "кидает товар с известного китайского сайта по поисковому запросу"
    cat = 'utils'
    protect = False

    def main(self, args):
        match, _, user, chat_id = args

        q = match[0]

        if q in ('дик', 'dick', 'хуй', 'член', 'пизда', 'вагина', 'секс', 'дилдо', 'страпон', "пенис", "penis", "увеличить"):
            return 'что ты такое пишешь, мразь, я приличная девочка!'

        if not q:
            q = 'спиннер'
            # return "необходимо ввести запрос к алиэкспресс"

        try:
            alicontent = requests.get("https://ru.aliexpress.com/wholesale?g=y&SearchText=" + q).content
        except requests.exceptions.ConnectionError:
            return "не удалось установить соеденение с алиекспресс попробуйте позже"

        soup = BeautifulSoup(alicontent, "lxml")
        items = soup.findAll("div", {"class": "item"})

        if not items:
            scripts = soup.findAll("script", {"type": "text/javascript"})
            if len(scripts) >= 2 and 'Служба недоступна' in scripts[1].text:
                return "я устала, спроси попозже"
            return "по введённому запросу не было найдено товаров"

        item = random.choice(items)

        product_class = item.find("a", {"class": "picRind history-item "})
        price_class = item.find("span", {"itemprop": "price"})
        orders_class = item.find("a", {"class": "order-num-a "})
        image_class = item.find("img", {"class": "picCore"})
        rating_class = item.find("span", {"class": "star star-s"})

        try:
            raw_link = re.match('//(ru.aliexpress.com/item/.*\.html)', product_class['href']).group(1)
            link = vk.utils.getShortLink(url=raw_link, private=1)['short_url']
        except:
            link = ""

        image_link = image_class.get('image-src', image_class.get('src'))
        photo = ''
        if image_link:
            image_path = re.match("(?:https:)?(.*\.jpg_)", image_class.get('image-src', image_link))
            if image_path:
                image = "https:" + image_path.group(1) + "640x640.jpg"
                image_data = requests.get(image).content
                with open(IMAGES_DIR + "aliexpress.jpg", "wb") as img:
                    img.write(image_data)

                upload = api.Upload(api.vk_session)
                photo_id = upload.photo_messages(IMAGES_DIR + "aliexpress.jpg", user['id'], chat_id, moderate=False)[0]["id"]
                photo = "photo%s_%d" % (BOT_ID, photo_id)

        if image_class:
            product = image_class["alt"]
        else:
            return "не удалось получить название товара..."

        price = price_class.text.replace(u'\xa0', '')
        if orders_class:
            orders = "заказов: " + re.match('.+[Зз]аказ.+\((\d+)\)', orders_class.find("em").text).group(1) + "\n"
        else:
            orders = ""

        if rating_class:
            rating = "рейтинг: " + re.match("Звёздный рейтинг: (.*)", rating_class['title']).group(1) + "\n"
        else:
            rating = ""

        return f'"{product}"\nцена: {price}\n{orders}{rating}\n{link}', photo


class discord_monitoring(Defined):
    exp = r'дис(?:корд)?(\sшобы)?\b'

    def main(self, args):
        match = args[0]

        server_info = requests.get('https://discordapp.com/api/guilds/{}/widget.json'.format('338712959456903170' if match[0] else '309767869011329037')).json()

        channels = {chan['id']: {'position': chan['position'], 'name': chan['name'], 'members': []} for chan in server_info['channels']}
        online_list = []

        for m in server_info['members']:
            channel_id = m.get('channel_id')
            if channel_id:
                channels[channel_id]['members'].append(m['username'])
            else:
                online_list.append(m['username'])

        channels = sorted(channels.values(), key=lambda v: v['position'])
        activity = ['{}: {}'.format(chan['name'], ', '.join(chan['members'])) for chan in channels if chan.get('members')]
        if online_list:
            activity.append('онлайн: {}'.format(', '.join(online_list)))

        return 'активность на "{}"\n\n{}'.format(server_info['name'], '\n'.join(activity) if activity else 'на сервере пусто')


class photostock(Defined):
    exp = r'(?:фото(?:сток)?|сток)(?:\s(.*))?(?:$|\s)'
    name = "фотосток"
    description = "отправляет случайное стоковое изображение по поисковому запросу"
    cat = 'utils'
    protect = False

    def main(self, args):
        match, _, user, chat_id = args

        q = match[0]

        if not q:
            return "необходимо ввести запрос к фотостоку"

        try:
            stockcontent = requests.get("https://ru.depositphotos.com/search/" + q.replace("\\", "") + ".html").content
        except requests.exceptions.ConnectionError:
            return "не удалось установить соеденение с фотостоком попробуйте позже"

        soup = BeautifulSoup(stockcontent, "lxml")
        items = [item for item in soup.findAll("img")[1:] if item.get('alt')]

        if not items:
            return "по введённому запросу не было найдено фотографий"

        image = random.choice(items)

        image_src = image['src'] if image.get('src') else image['data-src']
        image_data = requests.get('https:' + re.match(r'(?:https?:)?(.+)', image_src).group(1)).content
        with open(IMAGES_DIR + "photostock.jpg", "wb") as img:
            img.write(image_data)

        upload = api.Upload(api.vk_session)
        photo_id = upload.photo_messages(IMAGES_DIR + "photostock.jpg", user['id'], chat_id, moderate=False)[0]["id"]
        photo = "photo%s_%d" % (BOT_ID, photo_id)

        return image['alt'].lower(), photo


class cotomatrix(Defined):
    exp = r'(?:кот(?:ы|оматрица)?)\b'
    name = "кот"
    description = "кидает котошутку 2008-2011 гг."
    cat = 'random'
    protect = False

    def parse_cotomatrix(self):
        matrix = requests.get("http://kotomatrix.ru/show/%d" % random.randint(39, 1000000))
        soup = BeautifulSoup(matrix.content, "lxml")
        image = soup.findAll("script", {"type": "text/javascript"})[-2]
        return re.search(r'pageImage:"(\S+)"', image.text)

    def main(self, args):
        image = None
        while not image:
            image = self.parse_cotomatrix()

        image_data = requests.get(image.group(1)).content
        with open(IMAGES_DIR + "cotomatrix.jpg", "wb") as img:
            img.write(image_data)

        upload = api.Upload(api.vk_session)
        photo_id = upload.photo_messages(IMAGES_DIR + "cotomatrix.jpg", args[2]['id'], args[3], moderate=False)[0]["id"]
        photo = "photo%s_%d" % (BOT_ID, photo_id)

        return "", photo


class test_config(Defined):
    exp = r'тест\b'
    name = "тест"
    description = "переключить в диалоге режим тестера, открывающий разрабатывающиеся и нестабильные команды"
    _test_commands = "\n".join(plugin.name for plugin in Defined.__subclasses__() if plugin.dev)
    full_desc = ("команды находящиеся в разработке:\n\n" + _test_commands) if _test_commands else 'ничего не разрабатывается'
    cat = 'service'

    def main(self, args):
        user    = args[2]
        chat_id = args[3]

        if chat_id is None:
            chat = user['id']
        else:
            chat = 2000000000 + chat_id

        if chat in pickles.dev:
            pickles.dev.remove(chat)
            state = "выключен"
        else:
            pickles.dev.append(chat)
            state = 'включен.\nузнай, какие команды тебе стали доступны, по команде "альф помощь тест"'

        return "режим тестера " + state


'''
class rasslabuha(Defined):
    exp = r'расс?лабуха(?:\.ру)?\b'
    name = "расслабуха"
    description = "кидает аудиорекламу лучшего сервера"
    cat = 'random'

    def main(self, args):
        return ("", "audio372716683_%d" % random.choice([
            456239023, 456239022, 456239021, 456239020, 456239019, 456239018
        ]))
'''


class ukrf(Defined):
    exp = r'(?:укрф)\s(\d+)'
    name = 'укрф'

    def main(self, args):
        match = args[0]

        page = requests.get('http://stykrf.ru/{}'.format(match[0]))
        if not page.ok:
            if page.status_code == 404:
                return 'у нас ещё такой хуйни не написали' 
            return 'война - это мир, свобода - это рабство, незнание - сила'
        soup = BeautifulSoup(page.content, 'lxml')
        tags = soup.find('div', {'class': 'entry-content'})
        answer = [soup.find('h1', {'class': 'entry-title'}).text.lower() + '\n']
        for tag in tags:
            if tag.name == 'p':
                answer.append(tag.text.lower())
            elif tag.name == 'h2':
                break
        return '\n'.join(answer)


class torrent(Defined):
    exp = r'(?:пират|тр[эе]кер|торр?[еэ]нт)(?:\s(.*))?'
    name = 'торрент'
    description = 'ищет магнет-ссылки по заданному запросу'
    cat = 'utils'
    protect = False

    def main(self, args):
        match = args[0]

        if match[0]:
            q = requests.utils.quote(match[0])
            tpage = requests.get("http://top-tor.org/search/" + q)
            soup = BeautifulSoup(tpage.content, "lxml")
            rows = soup.find_all("tr", {"class": "gai"})
            if not rows:
                return 'че за хуйню ты мне подсунул? таких торрентов нет!'
            links = [row.find_all('a', {'class': None}) for row in rows[:10]]
            return "найдены раздачи на трекере:\n\n" + '\n'.join(['{}\n{}\n'.format(link[1].string.strip(), link[0]['href']) for link in links])

        else:
            return "необходимо ввести поисковый запрос торрента"


class not_dick(Defined):
    exp = r'не\sхуй\b'

    def main(self, args):
        user    = args[2]
        chat_id = args[3]

        if chat_id is None:
            user_not_dick = "АЛЬФ"
            user_dick = user["first_name"]
        else:
            chat_users = api.vk.messages.getChatUsers(chat_id=chat_id, fields='screen_name')
            # prob = (int(md5(str(user['id']).encode('utf-8')).hexdigest(), 16)) % len(users)
            users = [u for u in chat_users if 'first_name' in u and 'last_name' in u]
            user_not_dick = random.choice(users)["last_name"]
            user_dick = random.choice(users)["first_name"]

        return f"{user_not_dick.upper()} НЕ ХУЙ {user_dick.upper()} ХУЙ\nПОКА"


class conference(Defined):
    exp = (r'(?:конфа)'
            r'(?:\s'
                r'(да|нет?|'
                r'(?:(не)?админ\s(\S+)(.*)?)|'
                r'(?:(не)?бан(?:\s(\S+)))|'
                r'((?:(удали(?:т[ьие])?)\s)?ссылк[ау])|'
                r'(флаги?(?:\s(\w+))?)|'
                r'(история)|'
                r'(?:"(.*)"\s)?(\S+)(?:\s(\d+))?(?:\s(\w+))?)'
            r')?'
           r'(?:$|\s)')
    name = "конфа"
    description = "покажет информацию о конфе, если она создана альфом"
    full_desc = '''альф конфа - покажет информацию о конфе, если она создана альфом
альф конфа [название конфы в кавычках] <перечисление участников через запятую> [предел участников] [флаги] - создать новую конфу
альф конфа флаги [флаги] - изменить флаги в текущей конфе

возможные флаги:
с - статичность названия
д - доступ к команде "альф кик <ссылка на кандидата>"
и - возможность инвайтить в конфу командой "альф инвайт"
флаги необходимо указывать слитным набором символов, например 'дс', указанные флаги будут активированы'''
    cat = 'chats'

    chat_requests = {}

    def flag_info(self, chat):
            return '''статичность названия: {}
возможность инвайта по команде: {}
возможность кика по голосованию: {}'''.format(
                ("присутствует" if chat.get("static") else "отсутствует"),
                ("присутствует" if chat.get("invite") else "отсутствует"),
                ("присутствует" if chat.get("demos") else "отсутствует"))

    def chat_info(self, chat):
            return '''айди этой конфы: {}{}
предел участников: {}
{}{}'''.format(
                chat["_id"], '\nназвание: %s' % chat['title'] if 'title' in chat else '', chat.get("limit", 250),
                self.flag_info(chat),
                ("\nадмины: {}".format(
                    ', '.join(['https://vk.com/id{}'.format(t) for t in chat['team']]))
                 if chat.get('team') else ""))

    def set_flags(self, match, chat={}):
        flags = {
            'с': ("static", True, False),
            'д': ("demos", True, False),  # кик участников по голосованию
            'и': ("invite", True, False)
        }
        for f, param in flags.items():
            if f in match:
                chat[param[0]] = param[1]
            else:
                chat[param[0]] = param[2]
        return chat

    def main(self, args):
        match   = args[0]
        message = args[1]
        user    = args[2]
        chat_id = args[3]

        if match[2]:
            if not chat_id:
                return "это не конфа"
            chat = database.chats.find_one({"_id": chat_id})
            if not chat:
                return 'это не моя конфа'
            if user['id'] != chat.get('creator'):
                return 'ты не создатель конфы'
            charge_id = parseid.user(match[2])
            if not charge_id:
                return 'неверный пользователь'
            if match[1]:
                action = '$pull'
                answer = "пользователь https://vk.com/id%d убран из списка админов конфы" % charge_id
            else:
                action = '$addToSet'
                answer = "пользователь https://vk.com/id%d добавлен в список админов конфы" % charge_id
            database.chats.update_one(
                {'_id': chat['_id']},
                {action: {'team': charge_id}})
            return answer

        if match[5]:
            if not chat_id:
                return "это не конфа"
            chat = database.chats.find_one({"_id": chat_id})
            if not chat:
                return "это не моя конфа"
            if user['id'] not in chat.get('team', []):
                return 'ты не админ конфы'
            charge_id = parseid.user(match[5])
            if not charge_id:
                return 'неверный пользователь'
            if match[4]:
                action = '$pull'
                answer = "пользователь https://vk.com/id%d убран из бан-листа конфы" % charge_id
            else:
                action = '$addToSet'
                answer = "пользователь https://vk.com/id%d добавлен в бан-лист конфы" % charge_id
            database.chats.update_one(
                {'_id': chat['_id']},
                {action: {'banned': charge_id}})
            return answer

        if not match[7]:
            if not match[0]:
                if chat_id is not None:
                    chat = database.chats.find_one({"_id": chat_id})
                    if chat:
                        if chat.get("bot_is_admin"):
                            return "у этой конфы следующие параметры:\n" + self.chat_info(chat)
                        elif chat.get("static"):
                            return f'айди этой конфы: {chat_id}\nя контролирую название этой конфы. текущее название:\n<<' + chat["title"] + '>>\n\nдля изменения вводи команду "альф название <название>", создающую опрос на изменение названия конфы.'

                    return f'айди этой конфы: {chat_id}'

                return "это не конфа"

            elif match[0] == 'да':
                chat = self.chat_requests.get(user["id"])
                if not chat:
                    return "у тебя нет запроса на конфу"

                title = chat.get("title")
                if not title:
                    title = "конфа альфа №%d" % database.chats.count()
                    chat["title"] = title

                try:
                    target = api.vk.messages.createChat(
                        user_ids=','.join(map(str, chat["members"])),
                        title=title
                    )
                except:
                    del self.chat_requests[user["id"]]
                    return "какой-то из введённых пользователей не находится у меня в друзьях"

                chat["_id"] = target

                answer = "эта конфа сгенерирована мной автоматически благодаря [id{id}|этому чуваку]\nу этой конфы следующие свойства:\n{info}".format(
                    id=user["id"], info=self.chat_info(chat))
                api.send(answer, to=2000000000 + target)

                database.chats.insert_one(chat)
                return "заходи я создала"

            elif match[0] in ('нет', 'не'):
                if user["id"] not in self.chat_requests:
                    return "у тебя нет запроса на конфу"

                del self.chat_requests[user["id"]]
                return "запрос на конфу отклонён"

        if match[6]:
            if not chat_id:
                return "это не конфа"
            chat = database.chats.find_one({"_id": chat_id})
            if not chat:
                return 'я не смогу получить ссылку в этой конфе'
            if user['id'] != chat.get('creator'):
                return 'ты не создатель конфы'
            invite_link = vk.messages.getInviteLink(peer_id=2000000000 + chat_id, reset=int(bool(match[7])))['link']
            return 'я создала новую ссылку на конфу, но тебе её не скажу, хахахахах' if match[7] else invite_link

        if match[8]:
            flags = match[9] if match[9] else ''
            update_dict = self.set_flags(flags)
            modified_count = database.chats.update_one({"_id": chat_id, "creator": user['id']}, {"$set": update_dict}).modified_count
            if modified_count:
                return 'флаги обновлены'
            else:
                return 'ты не можешь менять тут флаги, чё ты доебался?'

        if match[10]:
            if not chat_id:
                return "это не конфа"
            chat = database.chats.find_one({"_id": chat_id})
            if user['id'] != message['admin_id'] and (not chat or user['id'] != chat.get('creator')):
                return 'ты не создатель конфы'
            chat = database.chats.find_one({"_id": chat_id})
            result = (not chat.get("stories", True)) if chat else False
            database.chats.update_one({"_id": chat_id}, {"$set": {"stories": result}}, upsert=True)
            return 'теперь я отправляю картинки из этой конфы модерам' if result else 'я больше не отправляю картинки из этой конфы модерам'

        values = map(parseid.user, match[12].split(','))
        members = [int(v) for v in values if v is not None] + [user['id']]
        if len(members) < 3:
            return 'в конфе не может быть меньше трёх участников'

        chat = {
            "_id": "???",
            "members": members,
            "creator": user['id'],
            "team": [user['id'], int(BOT_ID)],
            "bot_is_admin": True
        }

        if match[11]:
            chat["title"] = match[11]
        else:
            chat["title"] = "конфа альфа №%d" % database.chats.count()

        if match[13]:
            limit = int(match[13])
            if limit > 3:
                chat["limit"] = limit
            else:
                chat["limit"] = 3
        else:
            chat["limit"] = 250

        if match[14]:
            chat = self.set_flags(match[14], chat)

        chat["banned"] = []

        self.chat_requests[user["id"]] = chat

        return '''ты собираешься создать конференцию со следующими параметрами:
%s

напиши "альф конфа да" чтобы подтвердить запрос или "альф конфа не" чтобы отклонить его''' % self.chat_info(chat)


class croco(Defined):
    exp = r'кр(?:око(?:дил)?)?(?:\s(?:(\w+|елена лена)|(адм\s(\S+)\s([+-]?\d+|сброс))))?$'
    name = "кроко"
    description = "информация об игре в крокодила"
    cat = 'games'
    hate_protected = True

    def main(self, args):
        match   = args[0]
        message = args[1]
        user    = args[2]
        chat_id = args[3]

        if match[1] and user["id"] == ADMIN:
            user_id = parseid.user(match[2])
            if not user_id:
                return "узер не найден"

            if match[3] == "сброс":
                result = database.stats.update_one(
                    {
                        "id": user_id,
                        "game": 0
                    },
                    {"$set": {
                        "points": 0,
                        "win": 0,
                        "total": 0
                    }}
                )
                if result.matched_count == 0:
                    return "пользователь https://vk.com/id%s ещё не играл в крокодила" % user_id
                return "статистика https://vk.com/id%s сброшена" % user_id

            result = database.stats.update_one(
                {
                    "id": user_id,
                    "game": 0
                },
                {"$inc": {"points": int(match[3])}}
            )
            if result.matched_count == 0:
                database.stats.insert_one(
                    {
                        "id": user_id,
                        "game": 0,
                        "points": int(match[3]),
                        "win": 0,
                        "total": 0
                    }
                )

            return "количество очков https://vk.com/id%s изменилось на %s" % (user_id, match[3])

        if not match[0]:
            plist = sorted(list(database.stats.find()), key=lambda u: u["points"], reverse=True)
            top = plist[:4]
            answer = 'для того чтобы начать игру вводи команду "альф кроко н"\n\nтоп 4 игроков:'
            for place, plstat in enumerate(top):
                answer += '\n{}. https://vk.com/id{} ({} - {})'.format(
                    place, plstat["id"], plstat["points"], (
                        "%d%%" % round(plstat["win"] / plstat["total"] * 100) if plstat["total"] else "игор нет"
                    )
                )

            if user['id'] not in [plstat["id"] for plstat in top]:
                try:
                    user_stat = next(stat for stat in enumerate(plist) if stat[1]["id"] == user['id'])

                    place, plstat = user_stat
                    answer += "\n...\n{}. https://vk.com/id{} ({} - {})".format(
                        place, user['id'], plstat["points"], (
                            "%d%%" % round(plstat["win"] / plstat["total"] * 100) if plstat["total"] else "игор нет"
                        )
                    )

                except StopIteration:
                    pass

            answer += "\n\nза отгадывание слова отгадавший получает 1 очко, а объяснявший это слово получает 3 очка"

            return answer

        if message.get('from_telegram', False):
            return 'для игры в крокодила через телеграм можно использовать @mafia_host_bot'

        if chat_id is None:
            return "в крокодила можно играть только в конфе"

        curgame = database.games.find_one({"id": chat_id, "game": 0})

        if match[0] in ("н", 'новый', 'начать', 'новая'):
            if not curgame:
                username = user["first_name"].lower()

                base, size = pickles.wordbase
                offset = random.randrange(size)
                base.seek(offset)
                base.readline()
                word = base.readline()[:-2]

                try:
                    api.send('для конфы "%s" я загадала тебе слово:\n%s' % (message['title'], word), to=user["id"])
                except:
                    return "я не смогла отправить тебе сообщение. скорее всего у тебя закрыто лс либо ты у меня в чс"

                database.games.insert_one({
                    'id': chat_id,
                    'game': 0,
                    'next': time() + 60,
                    'owner': user['id'],
                    'name': username,
                    'word': word,
                    'alert': 0
                })

                answer = '''игра начата!
{owner} у тебя есть 2 минуты на объяснение слова, которое я отослала тебе в лс.

участник конфы, ты должен угадать слово, которое я загадала.
помни о правилах игры:
1. если {owner} начнёт использовать однокоренные слова, игнорь этого пидораса
2. если {owner} решит написать само слово, посоветуй ему психологическую помощь
3. чтобы проверить своё предположение о загаданном слове, используй команду "альф кроко <слово>"

глхф'''.format(owner=username)

                return answer

            else:
                return "игра в этой конфе уже идёт.\nиграет " + curgame["name"]

        else:
            if not curgame:
                return "в этой конфе ещё нет игры"

            if match[0] == 'елена лена':
                return '%s угадал слово елена лена и получает очко, благодаря чему %s получает три очка!\nгг' % (user['first_name'].lower(), curgame['name'])

            if match[0].replace('ё', 'е') != curgame["word"]:
                return

            if user["id"] != curgame["owner"]:
                ownerid = curgame["owner"]

                if not database.stats.find_one({"id": ownerid}):
                    database.stats.insert_one({
                        "id": ownerid,
                        "game": 0,
                        "points": 3,
                        "win": 1,
                        "total": 1
                    })
                else:
                    database.stats.update_one(
                        {"id": ownerid},
                        {"$inc": {
                            "total": 1,
                            "win": 1,
                            "points": 3
                        }}
                    )
                if not database.stats.find_one({"id": user['id']}):
                    database.stats.insert_one({
                        "id": user['id'],
                        "game": 0,
                        "points": 1,
                        "win": 0,
                        "total": 0
                    })
                else:
                    database.stats.update_one(
                        {"id": user['id']},
                        {"$inc": {
                            "points": 1
                        }}
                    )

                database.games.delete_one({"id": chat_id, 'game': 0})
                return "%s угадал слово %s и получает очко, благодаря чему %s получает три очка!\nгг" % (user['first_name'].lower(), curgame['word'], curgame['name'])

            else:
                ownerid = curgame["owner"]

                if not database.stats.find_one({"id": ownerid}):
                    database.stats.insert_one(dict(
                        id=ownerid,
                        game=0,
                        points=-1,
                        win=0,
                        total=1
                    ))
                else:
                    database.stats.update_one({"id": ownerid}, {"$inc": {
                        "total": 1,
                        "points": -1
                    }})

                database.games.delete_one({"id": chat_id, 'game': 0})

                return random.choice([
                    "наебать меня решил?",
                    "а чтобы объяснить мозгов не хватает?"
                ]) + "\nя отменил игру и забрал у тебя 1 очко."


class emojitranslate(Defined):
    exp = r'(?:шрифт\s)?(?:(нихон(?:го)?))(?:\s(.+))?(?:\s|$)'
    name = "нихонго"
    description = "перевести текст на японский язык"
    cat = 'utils'

    def main(self, args):
        match = args[0]

        if not match[1]:
            return "напиши текст для перевода"

        query = match[-1].lower()

        alphabet = 'абвгдеёжзийклмнопрстуфхцчшщъыьэюя' + 'abcdefghijklmnopqrstuvwxyz'

        if match[0]:
            alphabet += ' 0123456789!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~'
            translation = (
                '卂石乃ㄏ亼仨仨水弓认认长人从廾囗冂卩匚丅丫中乂凵丩山山乙辷乙彐扣牙'
                '卂乃匚ᗪ仨千Ꮆ廾丨ﾌ长ㄥ从几囗卩Ɋ尺丂丅ㄩᐯ山乂ㄚ乙'
                '　０１２３４５６７８９！＂＃＄％＆＇（）＊＋，－．／：；＜＝＞？＠［＼］＾＿｀｛｜｝～'
            )

        charset = set(alphabet + string.printable + '«»')
        if any(l not in charset for l in query):
            return 'в твоём запросе есть символы, которые я не могу перевести'

        transtab = str.maketrans(alphabet, translation)
        return query.translate(transtab)


class question_cipher(Defined):
    exp = r'\?\s(?:([?⁇]+)|(.+))$'
    _repltab = {'0': '?', '1': '⁇'}

    def bin_to_question_marks(self, s):
        return s.replace('0', self._repltab['0']).replace('1', self._repltab['1'])

    def question_marks_to_bin(self, s):
        return s.replace(self._repltab['0'], '0').replace(self._repltab['1'], '1')

    def main(self, args):
        match = args[0]

        alphabet = 'абвгдежзийклмнопрстуфхцчшщъыьэюя' + 'abcdefghijklmnopqrstuvwxyz' + ' ,!.-'

        if match[0]:
            step = (len(alphabet) - 1).bit_length()
            query = self.question_marks_to_bin(match[0])
            if len(query) % step:
                return 'неверный формат данных'
            return 'переведённый текст:\n<<' + ''.join([alphabet[int(query[m:m + step], 2)] for m in range(0, len(query), step)]) + '>>'

        elif all(ch in alphabet + 'ё' for ch in match[1].lower()):
            query = match[1].lower().replace('ё', 'е')
            return ''.join([self.bin_to_question_marks('{:06b}'.format(alphabet.index(ch))) for ch in query])

        else:
            return 'неверный формат данных'


class invite(Defined):
    exp = r'инвайт\s(\S+)'

    def main(self, args):
        match   = args[0]
        user    = args[2]
        chat_id = args[3]

        user_adding = parseid.user(match[0])
        if user_adding is None:
            return 'хуйню вписал какую то ебливую и рад, узера дай мне'

        if user['id'] != ADMIN and database.chats.find_one({'_id': chat_id, 'bot_is_admin': True, 'invite': {'$ne': True}}):
            return 'сам добавляй своего говнаря, я не ответственнен за добавляемый в мою конфу мусор'

        try:
            api.vk.messages.addChatUser(user_id=user_adding, chat_id=chat_id)
        except:
            return 'чёто не выходит добавить этого чувака, либо его нет у меня в друзьях, либо он уже в конфе'


class mlp(Defined):
    exp = r'млп|по?н[ие]\b'
    name = "млп"

    def main(self, args):
        # здесь был код, который пересылает серии mlp из группы, но вк их всех вырезал
        return 'пони умные милые добрые в отличие от тебя'


class online(Defined):
    exp = r'(?:((?:онлайн\s)?маяк)|(?:онлайн))(?:\s|$)'
    name = "онлайн"
    description = "показывает сколько человек в конфе в сети"
    cat = 'utils'

    beacon = 'данное сообщение отправлено с целью получения оповещения теми пользователями социальной сети вконтакте которые одновременно находятся в конференции и подключены к сайту вконтакте посредством использования сети интернет на своём персональном компьютере или же при помощи приложения на своём мобильном устройстве. с большой долей вероятности данная команда была использована для того чтобы те участники конференции которые могут своевременно отреагировать на оповещение обратили своё внимание на информацию которой отправитель команды собирается поделиться.'

    def beacon_generator(self, user_tuple):
        index, user = user_tuple
        return f"[id{user['id']}|{self.beacon[index]}]"

    def main(self, args):
        match   = args[0]
        message = args[1]
        chat_id = args[3]

        if chat_id is None:
            return "эта команда работает только в конфе"

        if match[0]:
            document = database.chats.find_one({'_id': chat_id, 'beacon': {'$exists': True}})
            if document:
                td = document['beacon'] + 180 - time()
                if td > 5:
                    return 'хватит дрочить конфу, маякни через {:.0f} секунд{}'.format(td, word_end(int(td), 'а', 'ы', ''))
            database.chats.update_one({'_id': chat_id}, {'$set': {'beacon': time()}}, upsert=True)

        chat = api.vk.messages.getChat(chat_id=chat_id)
        chat_users = api.vk.users.get(user_ids=','.join(map(str, chat['users'])), fields="online")
        online_users = list(filter(lambda u: u["online"], chat_users))

        if match[0]:
            if len(online_users) <= 1:
                return 'но никто не пришёл...'
            return "".join(map(self.beacon_generator, enumerate(online_users))) + self.beacon[len(online_users):]

        mobile_users = list(filter(lambda u: u.get("online_mobile"), online_users))

        return f"""в конфе <<{message['title']}>>:

всего активных участников: {len(chat_users)}
онлайн с пк: {len(online_users) - len(mobile_users)}
онлайн с мобилы: {len(mobile_users)}
всего онлайн: {len(online_users)}"""


class report(Defined):
    exp = r'репорт(\s(?:(в\sконфу)|(?:([+-])\s(\S+))|((к?(\S+)\s)?(.*))))?'
    name = "репорт"
    description = "послать жалобу или предложение моему психатерапевту (будешь слать хуйню - попадёшь в список петучей)"
    cat = 'service'

    _report_chat = 1000

    def main(self, args):
        global redirect_reports_to_chat

        match   = args[0]
        message = args[1]
        user    = args[2]
        chat_id = args[3]

        if not match[0] and message.get("fwd_messages") is None:
            if redirect_reports_to_chat:
                chat = api.vk.messages.getChat(chat_id=self._report_chat)
                chat_users = api.vk.users.get(user_ids=','.join(map(str, chat['users'])), fields="online")
                online_users = list(filter(lambda u: u["online"], chat_users))
                support_users = '\n'.join(['[id%d|%s %s]' % (u['id'], u['first_name'], u['last_name']) for u in online_users if u['id'] != int(BOT_ID)])
            else:
                support_users = '[id{}|альфред чацкий]'.format(ADMIN)
            return 'на репорты отвечают:\n' + support_users.lower()

        if user['id'] == ADMIN:
            if match[1]:
                redirect_reports_to_chat = not redirect_reports_to_chat
                if redirect_reports_to_chat:
                    return 'все репорты теперь перенаправляются в саппорт'
                else:
                    return 'все репорты теперь идут только в лс чацкому'

            elif match[2]:
                target = parseid.user(match[3])

                if target is not None:
                    if match[2] == '+':
                        try:
                            vk.messages.addChatUser(chat_id=self._report_chat, user_id=target)
                        except:
                            pass
                        action = '$set'
                        answer = f'я дала пользователю https://vk.com/id{target} право отвечать на репорты'
                    else:
                        try:
                            vk.messages.removeChatUser(chat_id=self._report_chat, user_id=target)
                        except:
                            pass
                        action = '$unset'
                        answer = f'я убрала у пользователя https://vk.com/id{target} право отвечать на репорты'
                    database.users.update_one({"_id": target}, {action: {"permissions.report": True}})
                    return answer

        if match[5] and (user['id'] == ADMIN or
                         (redirect_reports_to_chat and
                          database.users.find_one({'_id': user['id'], 'permissions.report': {'$eq': True}}))):
            target = parseid.user(match[6])

            if target is not None:
                repmsg = 'репорт от {name}:\n{message}\n\nдля ответа используй команду "альф репорт"'.format(
                    name='саппорта' if redirect_reports_to_chat else 'альфреда чацкого', message=match[7])

                try:
                    if match[5][0] != 'к':
                        api.send(repmsg, to=target)
                        return "репорт отправлен к https://vk.com/id%d" % target

                    else:
                        api.send(repmsg, to=2000000000 + target)
                        return "репорт отправлен в конфу №%d" % target

                except vk_api.vk_api.ApiError as error:
                    error_msg = "не удалось отправить репорт. "
                    if error.code == 7:
                        return error_msg + "меня кикнули из конфы №%d." % target
                    return error_msg + "номер ошибки: %d" % error.code

        repmsg = '[id{id}|{name} {surname}] ({id}{chat})'.format(
                 id=user['id'], name=user['first_name'], surname=user['last_name'],
                 chat=("/%d" % chat_id if chat_id is not None else ""))

        repdict = {'message': repmsg, 'forward_messages': message['id']}

        if redirect_reports_to_chat:
            api.send(repdict, to=2000000000 + self._report_chat)
            return 'репорт отправлен в саппорт'

        api.tgbot.send_message(TELEGRAM_ADMIN, repmsg + '\n' + message['body'])
        return 'репорт отправлен чацкому'


class voice(Defined):
    exp = r'голос(?:\sмат\s(\w+))?(?:\s|$)'

    def main(self, args):
        match = args[0]
        user  = args[2]

        voice_user = database.users.find_one({"_id": user["id"]})
        voice_state = voice_user.get('voice', True)
        database.users.update_one({'_id': user['id']}, {'$set': {'voice': not voice_state}})

        if voice_state:
            return 'я больше не слушаю твои сообщения'
        else:
            return 'я начала слушать твои голосовые сообщения'


class turn_off(Defined):
    exp = r"запус(ти|кай)\sпротокол\sсамоуничтожения$"
    permission = [ADMIN]

    def main(self, args):
        api.shutdown()


class really(Defined):
    exp = r'в\s?натуре\b'
    name = 'внатуре'

    def main(self, args):
        return 'внатууууууУУУУРЕЕеЕеееЕЕеееЕЕЕЕЕ'


class rand(Uncertain):
    exp = r'ранд(?:\s.*|\b)'

    def main(self, args):
        return 'твоё рандомное число - {}'.format(random.randint(1, 999999999) if random.random() <= 0.15 else 880471127)


class tell_age(Uncertain):
    exp = r"\bсколько\sтебе\s(?:лет|годиков)\b"

    def main(self, args):
        age = timedelta(seconds=time() - 1482578999)

        years = age.days // 365
        days = age.days - (years - years // 4) * 365 - years // 4 * 366
        hours = age.seconds // 3600
        minutes = (age.seconds // 60) % 60
        seconds = age.seconds % 60

        age_tuple = years, days, hours, minutes, seconds

        answer = "мне %d {} %d д{} %d час{} %d минут{} и %d секунд{}.".format(
            word_end(age_tuple[0], 'год', 'года', 'лет'),
            word_end(age_tuple[1], 'ень', 'ня', 'ней'),
            word_end(age_tuple[2], '', 'а', 'ов'),
            word_end(age_tuple[3], 'а', 'ы', ''),
            word_end(age_tuple[4], 'а', 'ы', '')
        ) % age_tuple
        return answer, None


class spravedlivo(Uncertain):
    exp = r'\bспр[оа]в[еи]длив[оа]\b'

    def main(self, args):
        return {'sticker_id': 163}


class choice(Uncertain):
    exp = r'("[а-яА-Яё\s]+"|[а-яА-Яё]+)\sили\s("[а-яА-Яё\s]+"|[а-яА-Яё]+)'
    sentiment = -1

    def main(self, args):
        match = args[0]
        user  = args[2]

        variants = list(map(lambda option: option.lower(), match))
        similarity = SequenceMatcher(None, variants[0], variants[1]).ratio()

        if appeal in "".join(variants):
            return "да ты охуел на меня пиздеть"

        if similarity == 1:
            answer = "ты вкурсе что это два одинаковых варианта или ты долбаёб?"
            return answer

        if similarity >= 0.85 and len(variants[0]) >= 8 and len(variants[1]) >= 8:
            answer = "блять ты думал пару букв поменяешь и я не замечу что ты выбираешь между одним и тем же ты чё думаешь я совсем тупая?"
            return answer

        prob = int(md5('{}{}'.format(user['id'], variants).encode('utf-8')).hexdigest(), 16) % 3

        answer = user['first_name'].lower() + ' '
        if prob == 0:
            answer += 'первый вариант'
        elif prob == 1:
            answer += 'второй вариант'
        else:
            answer += 'шо то хуйня шо это хуйня'

        return answer


class dobrodey(Uncertain):
    exp = r'^такое говорят либо тоэферы,либо пидоры\.\.\.\. как я вижу хуй в твоей жопе не просто так, хоть тоэферы и пидоры в настоящие время одно и тоже\.\.\.\. ты еще скажи что овервотч копия тф\.\. ?\nу альфа совсем другой принцип пририсовывание хуя, который даже не вращается по оси,а просто пастится вниз\. в то время как ретард вырезает область где хуй смотрится больше всего,что вам тоэферам должно быть повкусу$'

    def main(self, args):
        return args[1]['body']


class who(Uncertain):
    exp = r'(^|\s)(по\s|про\s|с\s|у\s|в\s)?к(то|ому|ого|ем)(\s.*)?'
    name = 'кто'

    sentiment = -2

    def main(self, args):
        match   = args[0]
        message = args[1]
        user    = args[2]
        chat_id = args[3]

        if not match[3]:
            return 'что "к%s" блять?' % match[2]
        else:
            if match[2] == 'то':
                name_case = 'nom'
            elif match[2] == 'ого':
                if match[1] == 'у ' or \
                   re.search('\sнет\s', match[3]):
                    name_case = 'gen'
                else:
                    name_case = 'acc'
            elif match[2] == 'ому':
                name_case = 'dat'
            elif match[2] == 'ем':
                name_case = 'ins'

            if chat_id is None:
                users = api.vk.users.get(user_ids=user['id'], name_case=name_case)
                prob = 0
            else:
                users = [u for u in api.vk.messages.getChatUsers(chat_id=chat_id, fields='screen_name', name_case=name_case) if 'first_name' in u]
                prob = (int(md5('{}{}'.format(user['id'], message['body']).lower().replace(' ', '').replace('?', '').encode('utf-8')).hexdigest(), 16)) % len(users)

            return (match[1] if match[1] else "") + users[prob]['first_name'].lower()


class stupid_question(Uncertain):
    exp = r'([\W0-9_]+)\?'
    sentiment = -2

    def main(self, args):
        return random.choice([
            'что это блять за вопрос такой?',
            'и чего ты ждёшь от меня?',
            'нахуй мне эти знаки?',
            'ты же понимаешь, что спрашиваешь о ёбаных символах?',
            'это какая-то нездоровая хуйня',
            'ты часто на улице подходишь к прохожему и тоже спрашиваешь у него ебалу вроде "два?? нижнее подчёркивание??? пять????"'
        ])


class exact_question(Uncertain):
    exp = r'\b(ч(то|ё|е|о|ем|его|ьих)|зачем|хули|где|куда|как|когда|(как|котор)(ой|ая|ое|ие|их|ых|ого)|сколько|почему|чему)\b'
    sentiment = -1

    def main(self, args):
        return random.choice([
            'я не знаю, я всего лишь девка',
            'откуда я знаю?',
            'я ебу, чё ты у меня то спрашиваешь?'
        ])


class question(Uncertain):
    exp = r'(.+)\?$'

    sentiment = -2

    def main(self, args):
        match = args[0]
        user = args[2]

        if (int(md5('{}{}'.format(user['id'], match[0]).lower().encode('utf-8')).hexdigest(), 16)) % 2:
            return "не"

        return "да"


class no_command(Uncertain):
    exp = r'^(' + appeal + r')$'
    sentiment = -0.5

    def main(self, args):
        return random.choice([
            'я',
            'а',
            'чё',
            'я тут',
            'здесь',
            'да-да',
            'чё хотел',
            'и чё это',
            'чё ты хотел',
            'нормально пиши',
            'чё ты хочешь от меня',
            'нормально пиши блять',
            'нахуй ты это пишешь мне',
            'это всё что тебе нужно было?',
            'радует то что ты хотя бы понял как ко мне обращаться',
            'а теперь напиши что-нибудь более информативное, долбаёб',
            'радует то что ты хотя бы понял как ко мне обращаться.\nа теперь напиши что-нибудь более информативное, долбаёб'
        ])


def travlya(target):
    return random.choice([
        'отсоси',
        'хуй соси',
        'соси жопу',
        'подставляй жопу',
        'собирай портфель',
        'мда ты походу тупее чем девка поздравляю'
    ]) + ' ' + random.choice([
        'лох',
        'чмо',
        'уебан',
        'петух',
        'долбаёб',
        'умственно не очень'
    ])


def sticker(target):
    return random.choice([
        'чё, повыёбываться решил?',
        'нахуй мне эти говнокартинки',
        'вау, большие смайлики, обосраться можно',
        'мда ты такой тупой уже даже буквами общаться не можешь',
        'бля вы внатуре тратите реальные деньги на эту парашу, когда могли их потратить мне на донат?'
    ])


def emoji(target):
    return '=)'
