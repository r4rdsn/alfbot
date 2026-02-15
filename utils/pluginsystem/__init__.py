from config import *
from utils.pluginsystem.types import *
from utils.logger import logger
from pickles import pickles
from ai import alf

import vk_api
import api
import random
from os import walk
from os.path import splitext
import sys
import traceback
import importlib
from db import database
from pymongo import ReturnDocument
import re
from time import time
from requests.exceptions import ConnectionError


def reload_plugins():
    for plugin in list(walk("plugins/"))[0][2]:
        name, ext = splitext(plugin)
        if ext == ".py":
            try:
                importlib.reload(sys.modules["plugins." + name])
            except KeyError:
                importlib.import_module('.' + name, "plugins")


appeal = APPEAL + r"\w*"


def update():
    importlib.reload(sys.modules["utils.pluginsystem.types"])
    importlib.reload(sys.modules["plugins"])
    reload_plugins()
    importlib.reload(sys.modules["commands"])


def load_commands():
    importlib.import_module("utils.pluginsystem.types")
    importlib.import_module("plugins")
    reload_plugins()
    importlib.import_module("commands")


def search(target, *args):
    message = args[0]
    user    = args[1]
    chat_id = args[2]

    try:
        commands = sys.modules["commands"]

        alfuser = database.users.find_one({"_id": user["id"]})
        send_args = {'to': target}

        if not alfuser:
            alfuser = {"_id": user["id"],
                       "last_message": message["body"],
                       "message_count": 1,
                       "iq": 100,
                       "time": message["date"]}
            database.users.insert_one(alfuser)

        elif user["id"] != ADMIN:
            if alfuser.get("last_message") == message["body"] and (message["date"] - alfuser["time"]) <= 60:
                count = database.users.find_one_and_update(
                    {'_id': alfuser['_id']}, {"$set": {"last_message": message["body"], "time": message["date"]}, "$inc": {"message_count": 1}},
                    returndocument=ReturnDocument.AFTER
                )["message_count"]

                if count == 4:
                    return "так блять %s ещё раз ты ту же самую хуйню напишешь - получишь по ебалу" % user["first_name"].lower(), send_args

                elif count > 4:
                    database.petuchi.update_one(
                        {"id": user["id"]},
                        {"$set": {
                            "mute": True,
                            'from': int(BOT_ID)
                        }, "$setOnInsert": {
                            "time": time() + 120,
                            "reason": "флуд"
                        }}, upsert=True)

                    answer = random.choice([
                        "я предупреждал, хули",
                        "ты заебал меня, лови бан",
                        "подумай пока над своим поведением",
                        "посиди в петучах пока не успокоишься",
                        "чё то ты буйный какой то слишком, держи бан"
                    ])

                    return answer, send_args
            else:
                database.users.update_one(
                    {'_id': alfuser['_id']},
                    {"$set": {"last_message": message["body"],
                              "message_count": 1,
                              "time": message["date"]}}
                )

        # if message.get('emoji') and user['id'] != ADMIN:
        #     return commands.emoji(target)

        is_petuch = False
        if user['id'] != ADMIN and database.petuchi.find_one({"id": user["id"]}):
            is_petuch = True

        if 'attachments' in message and message['attachments'][0]['type'] == 'sticker':
            return commands.sticker(target), send_args

        sentiment = alfuser.get('sentiment', 10)

        for plugin_collection in Plugin.__subclasses__():
            trigger = re.search(
                plugin_collection.extra + r"(.*)",
                message["body"],
                re.DOTALL | re.IGNORECASE)
            if not trigger:
                continue
            if plugin_collection.extra:
                regex = re.match
            else:
                regex = re.search
            for plugin in plugin_collection.__subclasses__():
                if not plugin.exp:
                    continue
                match = regex(plugin.exp, trigger.group(1), re.DOTALL)
                if match:
                    if is_petuch and not plugin.petuch_protected:
                        return commands.travlya(target), send_args

                    if plugin.permission and user['id'] not in plugin.permission:
                        return commands.no_permission(), send_args

                    if plugin.dev and (user["id"] if not chat_id else 2000000000 + chat_id) not in pickles.dev:
                        return commands.no_test(), send_args

                    if plugin.name:
                        try:
                            stats['cmd_stats'][plugin.name] += 1
                        except KeyError:
                            stats['cmd_stats'][plugin.name] = 1

                    if user['id'] != ADMIN:
                        if sentiment < 10 or plugin.sentiment < 0:
                            database.users.update_one({'_id': alfuser['_id']}, {'$set': {'sentiment': sentiment + plugin.sentiment}})

                        if sentiment + plugin.sentiment < -10 and plugin.sentiment < 0:
                            if sentiment > -10:
                                return "всё, ты заебал меня с тупыми командами, я тебя больше не слушаю", send_args
                            return

                        if sentiment < 0:
                            chance = random.random()
                            if chance < 0.5 and not plugin.hate_protected:
                                return random.choice([
                                    "да пошёл ты нахуй, говноед",
                                    "сука, как ты меня заебал, может пойдёшь делом займёшься?",
                                    "да отъебешься ты от меня когда-нибудь?",
                                    "ебучий мудила, отвали от меня",
                                    "я тебя ненавижу, умри"
                                ]), send_args

                            if chance < 0.9 and plugin.sentiment < 0:
                                return

                    answer = plugin().main((match.groups(),) + args)
                    if answer:
                        send_args['protect'] = plugin.protect
                        send_args['creative'] = alfuser.get('creative', False)
                        return answer, send_args
                    return

        if is_petuch:
            return commands.travlya(target), send_args

        # sentiment -= 0.5
        # database.users.update_one({'_id': alfuser['_id']}, {'$set': {'sentiment': sentiment}})

        msg_wo_appeal = re.sub(r"(\s|^)" + appeal + r"|" + appeal + r"(\s|$)", "", message["body"]).replace("\n", " ")
        return alf.reply(str(user['id']), msg_wo_appeal), send_args

    except api.Shutdown:
        from bot import safe_shutdown
        safe_shutdown()

    except vk_api.vk_api.ApiError as error:
        if error.code == 7:
            pass
        else:
            raise error

    except vk_api.vk_api.ApiHttpError:
        pass

    except ConnectionError:
        logger.error("ошибка интернета")
        return 'у меня лагнул интернет, попробуй ещё раз', send_args

    except:
        logger.error("ошибка при выполнении команды", exc_info=True)
        if 'plugin' in locals() and plugin.dev:
            return 'команда не завелась.\n' + traceback.format_exception_only(*sys.exc_info()[:2])[0].lower(), send_args

        api.tgbot.send_message(TELEGRAM_ADMIN, "ошибка при выполнении команды ({}{}):\n\n".format(message['user_id'], f'/{chat_id}' if chat_id else '') + message['body'] + "\n\n" + '\n'.join(traceback.format_exc().splitlines()[-20:]))
        photos = api.vk.photos.get(album_id=256992470)['items']
        send_args['protect'] = False
        return ('''блять, всё сломалось!
чацкий уже получил репорт о проблеме и в ближайшее время предпримет необходимые действия для устранения возникшей ошибки.
пока что постарайся не наебнуть меня ещё раз.''',
        "photo{}_{}".format(BOT_ID, random.choice(photos)['id'])), send_args

