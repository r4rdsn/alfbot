from config import *
from utils import pluginsystem
from utils import voice

from games import game_watchdog

from db import database
from utils.logger import logger, log_incoming_message, log_outcoming_message, c
import api
from api import *
from rcon import rcon
from executor import executor

import re
import sys
import html
from sys import modules
from threading import Thread
from pickles import pickles, write
from vk_api.longpoll import VkLongPoll, VkEventType
import importlib
import traceback
from time import time, sleep

from vk_api.exceptions import ApiError, ApiHttpError
from json.decoder import JSONDecodeError
from requests.exceptions import ReadTimeout, ConnectionError


def chat_info(chat):
        return '''айди этой конфы: {}{}
предел участников: {}
статичность названия: {}
возможность инвайта по команде: {}
возможность кика по голосованию: {}{}'''.format(
            chat["_id"], '\nназвание: %s' % chat['title'] if 'title' in chat else '', chat.get("limit", 250),
            ("присутствует" if chat.get("static") else "отсутствует"),
            ("присутствует" if chat.get("invite") else "отсутствует"),
            ("присутствует" if chat.get("demos") else "отсутствует"),
            ("\nадмины: {}".format(
                ', '.join(['https://vk.com/id{}'.format(t) for t in chat['team']]))
             if chat.get('team') else ""))


def reload_commands():
    pluginsystem.update()
    importlib.reload(modules["utils.pluginsystem"])
    importlib.reload(modules["utils.voice"])


def respond_to_capital(event, chat_id):
    if not database.users.find_one({'_id': int(event.user_id), 'case_insensitive': True}):
        handling_code = '''
        var msgid = %d;
        API.messages.markAsRead({"message_ids": msgid});
        var chat_id = %s;
        var target = 0;
        if (chat_id) {
            target = 2000000000+chat_id;
        }
        else {
            target = %s;
        }
        API.messages.setActivity({"type": "typing", "peer_id": target});
        return target;
        ''' % (event.message_id, str(chat_id) if chat_id is not None else "null", event.user_id)
        target = vk.execute(code=handling_code)
        database.users.update_one(
            {'_id': int(event.user_id)},
            {'$set': {'case_insensitive': True}},
            upsert=True)
        api.send('маленькими буквами пиши животное блять', to=target)


def respond(event, chat_id):
    handling_code = '''
    var msgid = %d;
    var message = API.messages.getById({"message_ids": msgid, "preview_length": 512}).items[0];
    API.messages.markAsRead({"message_ids": msgid});
    var chat_settings = API.messages.getConversationsById({"peer_ids": message.peer_id}).items[0].chat_settings;
    message.title = chat_settings.title;
    message.users_count = chat_settings.members_count;
    var user = API.users.get({"user_ids": message.from_id, "fields": "sex,city,is_friend"})[0];
    var sub = false;
    if (user.is_friend) {
        sub = API.groups.isMember({"group_id": 135209264, "user_id": user.id});
        if (sub) {
            API.friends.delete({"user_id": user.id});
        }
    }
    var chat_id = %s;
    var target = 0;
    if (chat_id) {
        target = 2000000000+chat_id;
    }
    else {
        target = user.id;
    }
    API.messages.setActivity({"type": "typing", "peer_id": target});
    return [message, user, target, sub];
    ''' % (event.message_id, str(chat_id) if chat_id is not None else "null")

    message, user, target, sub = vk.execute(code=handling_code)
    if not user:
        return

    if sub:
        api.send(
            'слышь, говноед, решил меня наебать? ты думал я настолько тупая и не замечу, что ты подписался на бота максима, пока я не видела? так пользуйся ботом максимом, если он тебе так нужен, гений. а мне больше не пиши.',
            to=target)
        vk.account.banUser(user_id=user['id'])
        return

    fwd_message = [message]
    while fwd_message[0].get('fwd_messages'):
        fwd_message, last_message = fwd_message[0]['fwd_messages'], fwd_message[0]
        new_message = (message['text'].strip() + ' ') if not re.match('^' + APPEAL + '$', last_message['text'].lower()) else ''
        for fwd in fwd_message:
            added_message = new_message + fwd['text'].strip()
            if len(added_message) > 512:
                break
            new_message = added_message + ' '
        message['text'] = new_message[:-1]

        if not fwd_message:
            api.send('да блять сколько можно пересылать это гавно?', to=target)
            return

        fwd_attachments = fwd_message[0].get('attachments')
        if fwd_attachments and not message.get('attachments'):
            message['attachments'] = fwd_attachments

    message['body'] = html.unescape(message['text'])
    del message['text']
    message['user_id'] = message['from_id']
    del message['from_id']
    if not message['attachments']:
        del message['attachments']

    log_incoming_message(message)

    response, send_args = pluginsystem.search(target, message, user, chat_id)
    if response:
        answer = api.send(response, **send_args)
        sent, attaches = answer
    else:
        sent, attaches = "", ""

    if sent or attaches:
        log_outcoming_message(message, sent, attaches)


def event_responder(event):
    if int(event.user_id) in pickles.botlist:
        return

    chat_id = event.chat_id
    action = event.raw[7]

    if chat_id is not None:
        source_act = action.get('source_act')
        if source_act:
            if source_act == "chat_kick_user":
                '''
                action_user = int(action["source_mid"])

                if chat_id != 1 and action["source_mid"] != action["from"] and (
                    action_user == 449552856 or database.raids.find_one({"_id": chat_id, "active": True, "members": {"$in": [action_user]}})
                ):
                    try:
                        api.vk.messages.addChatUser(chat_id=chat_id, user_id=action_user)
                    except Exception as e:
                        pass
                        # api.send("внимание! мы потеряли [id%d|одного из бойцов!]" % action_user, to=2000000000 + chat_id)
                '''

            elif (source_act == "chat_invite_user" and action["source_mid"] == BOT_ID) or source_act == "chat_create":
                if chat_id > pickles.chat_count:
                    pickles.chat_count = chat_id
                    if chat_id in (2999, 3999, 4999, 5999, 6999, 7999, 8999):
                        target = vk.messages.createChat(user_ids='207850121,59966138,173665970', title=f'зарезервированная конфа {chat_id+1}')
                        database.chats.insert_one({'_id': target, 'bot_is_admin': True})
                try:
                    answer = "вечер в хату, арестанты"
                    api.send(answer, to=2000000000 + chat_id)
                    log_outcoming_message({'user_id': action['from'], 'chat_id': f'{c.w}{chat_id}{c.e}'}, answer)
                except:
                    pass

            elif source_act == "chat_invite_user":
                kick = False
                if chat_id == 1:
                    if not database.chats.find_one({"_id": chat_id, "team": int(action["from"])}):
                        kick = True
                else:
                    alf_chat = database.chats.find_one({"_id": chat_id})
                    if alf_chat and alf_chat.get("bot_is_admin") and (
                       int(action["source_mid"]) in alf_chat.get("banned", []) or len(api.vk.messages.getChat(chat_id=chat_id)['users']) > alf_chat.get('limit', 250)):
                        kick = True
                if kick:
                    api.vk.messages.removeChatUser(chat_id=chat_id, user_id=action["source_mid"])
                    """
                    answer = '''здарова новенький!\nтебя добавили в конфу, созданную мной автоматически. короче я тут пахан
эта конфа отличается от обычных тем, что здесь нет самодержавной власти какого-нибудь петуха который может кикнуть всех потому что у него плохой день, а также следующими особенностями:\n'''
                    answer += chat_info(alf_chat)
                    api.send(answer, to=2000000000 + chat_id)
                    """

            elif source_act == "chat_title_update":
                alf_chat = database.chats.find_one({"_id": chat_id})
                if alf_chat and event.subject != alf_chat.get("title"):
                    if alf_chat.get("static"):
                        api.vk.messages.editChat(
                            chat_id=chat_id,
                            title=alf_chat["title"]
                        )
                    else:
                        database.chats.update_one(
                            {'_id': alf_chat['_id']},
                            {'$set': {'title': event.subject}}
                        )
                # else:
                #     raid = database.raids.find_one({"_id": chat_id, "active": True})
                #     if raid and event.subject != raid.get("title"):
                #         database.raids.update_one({'_id': raid['_id']}, {'$set': {'title': event.subject}})

            return

    if api.CAPTCHA_LOCKER or (database.petuchi.find_one({"id": int(event.user_id), "mute": True}) and int(event.user_id) != ADMIN):
        return

    if action.get('attach1_kind') == 'audiomsg':
        if not (
            database.users.find_one({'_id': int(event.user_id), 'voice': False}) or
            database.petuchi.find_one({'id': int(event.user_id)})
        ):
            voice.voice_analyzer(event, chat_id)
        return

    capital_appeal = re.search(CASE_INSENSITIVE, event.text)

    if re.search(TRIGGER, event.text) or (chat_id is None and not capital_appeal):
        respond(event, chat_id)
        return

    elif capital_appeal:
        respond_to_capital(event, chat_id)
        return


def listen():
    global stats
    logger.info("готов принимать сообщения  ")

    stats["run"] = time()
    get_stats = stats["get"]

    polling = VkLongPoll(vk_session)
    poll(polling, get_stats)


def poll(polling, get_stats):
    while True:
        try:
            for event in polling.listen():
                if not (event.type == VkEventType.MESSAGE_NEW and event.to_me and event.user_id is not None):
                    continue

                get_time = time() - event.raw[4]

                try:
                    if get_time < get_stats["min"]:
                        get_stats["min"] = get_time
                    elif get_time >= get_stats["max"]:
                        get_stats["max"] = get_time

                except TypeError:
                    get_stats["min"] = get_time
                    get_stats["max"] = get_time

                get_stats["sum"] += get_time
                get_stats["count"] += 1

                executor.submit(event_responder, event)

        except JSONDecodeError:
            logger.error("вк выдал хуйню")
            continue

        break


def safe_shutdown():
    try:
        rcon.disconnect()
    except:
        pass
    pickles.attr_to_dict()
    write(pickles.data)
    vk.account.setOffline()
    sys.exit()


def exception_handler():
    while True:
        try:
            listen()

        except KeyboardInterrupt:
            print()
            logger.info("выключаюсь...")
            safe_shutdown()

        except (ReadTimeout, ConnectionError, ApiError, ApiHttpError):
            logger.error("вк сдох, перезапускаюсь...")

            for s in range(4, -1, -1):
                print('секунд осталось до возобновления работы:', s, end='\r')
                sleep(1)

            continue

        except Exception as e:
            logger.critical("неизвестная ошибка", exc_info=True)

            logger.info("пытаюсь отправить репорт об ошибке в вк")
            try:
                vk.messages.send(message="критическая ошибка\n" + traceback.format_exc(), user_id="59966138")
                logger.info("сообщение успешно отправлено")
            except:
                logger.error("сообщение не удалось отправить", exc_info=True)

            logger.info("выключаюсь...")
            safe_shutdown()


def updater():
    while True:
        try:
            executable_code = '''\
            API.account.setOnline();
            var friend_requests = API.friends.getRequests();
            var govno_group = 135209264;
            var friend = friend_requests.items[0];
            var user_is_govnoed = API.groups.isMember({"group_id": govno_group, "user_id": friend});
            if (!user_is_govnoed) {
                API.friends.add({"user_id": friend});
            } else {
                API.friends.delete({"user_id": friend});
            }
            var priends = API.friends.getRequests({"out": 1});
            var i = 0;
            while (i < priends.count) {
                API.friends.delete({"user_id": priends.items[i]});
                API.account.banUser({"user_id": priends.items[i]});
                i = i + 1;
            }
            return priends.items;
            '''

            try:
                priends = vk.execute(code=executable_code)
            except (ConnectionError, ApiError, ApiHttpError):
                priends = []

            if priends:
                database.petuchi.insert_many([
                    {"id": p,
                     "time": 0,
                     "reason": "удаление бота из друзей",
                     "hide": True,
                     "ban_time": time(),
                     "from": int(BOT_ID)
                     }
                for p in priends])
        except:
            vk.messages.send(user_id=ADMIN, message=traceback.format_exc())
        finally:
            database.petuchi.delete_many({"time": {"$lte": time(), "$ne": 0}})
            database.codes.delete_many({"time": {"$lte": time()}})
            sleep(5)


# def start_server():
#     with socketserver.TCPServer(("", 1337), http.server.SimpleHTTPRequestHandler) as httpd:
#         httpd.serve_forever()


def telegram_polling():
    while True:
        try:
            tgbot.polling(none_stop=True)
        except:
            continue


def main():
    pluginsystem.load_commands()

    updater_thread = Thread(target=updater)
    updater_thread.daemon = True
    updater_thread.start()

    bridge_thread = Thread(target=telegram_polling)
    bridge_thread.daemon = True
    bridge_thread.start()

    game_thread = Thread(target=game_watchdog)
    game_thread.daemon = True
    game_thread.start()

    # cwd = os.getcwd()
    # os.chdir('/root/pictures')
    # server_thread = Thread(target=start_server)
    # server_thread.daemon = True
    # server_thread.start()

    exception_handler()


if __name__ == "__main__":
    main()
