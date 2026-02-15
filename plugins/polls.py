from config import *
import api
from db import database, get_new_id
from pymongo import ReturnDocument
from utils import parseid
from utils.pluginsystem.types import Defined


def word_end(n, s1, s2, s3):
    if n % 10 == 1:
        return s1
    if 2 <= n % 10 <= 4 and not 12 <= n <= 14:
        return s2
    return s3


class poll(Defined):
    exp = (r'(?:опрос'
            r'('
                r'$|\s"(.*)"\s?([0-9]{0,3})|'
                r'\s(\d+)%?\s?(да$|ага$|\+$|нет?$|-$|отмена$)?'
            r')'
           r')|(?:'
            r'кик\s(\S+)|'
            r'название\s((?:(сразу)\s)?(.+))'
           r')')
    name = "опрос"
    description = "показывает опросы в конфе"
    full_desc = '''"альф опрос" - чтобы посмотреть все опросы конфы
"альф опрос <название в кавычках> <доля участников в конфе для завершения опроса в процентах>" - создать новый опрос
"альф опрос <id опроса> <да/не>" - проголосовать в существующем опросе
"альф опрос <id опроса> отмена" - отменить существующий опрос

специальные опросы - это опросы, при положительном завершении которых альф выполняет определённое действие. при их отмене создателем опроса результат не выводится и действие не выполняется. количество участников в конфе для завершения опроса для специального опроса указать нельзя, соответственно она всегда равна стандартному значению, указанному ниже.

список специальных опросов и действия при их завершении:
"альф кик <ссылка на пользователя или его айди>" - исключает пользователя из конфы, созданной альфом ("альф помощь конфа" для подробностей).
"альф название <название>" - меняет название в любой конфе и делает его статичным (при попытке изменить статичное название альф меняет его обратно, соответственно, сменить статичное название можно только таким же опросом).

долю участников при создании опроса можно не указывать. по умолчанию она равна 15'''
    cat = 'chats'

    def result_string(self, poll, pos, neg, neut):
        if poll['yes'] > poll['no']:
            return pos
        elif poll['yes'] < poll['no']:
            return neg
        else:
            return neut

    def main(self, args):
        match   = args[0]
        message = args[1]
        user    = args[2]
        chat_id = args[3]

        if chat_id is None:
            answer = 'эта команда работает только в конфочках'
            return answer

        if match[5]:
            if user['id'] == ADMIN:
                kick_id = parseid.unknown(match[5])
                try:
                    api.vk.messages.removeChatUser(chat_id=chat_id, member_id=kick_id)
                    return
                except Exception as e:
                    return 'не удалось кикнуть пидораса из конфы'

            chat = database.chats.find_one({"_id": chat_id, "bot_is_admin": True})
            if not chat:
                return 'это не моя конфа. я не могу здесь кикать людей.\nлучше создай обычный опрос (альф опрос "кикнуть пидара?")'
            #     members = api.vk.messages.getConversationMembers(peer_id=2000000000 + chat_id)
            #     for m in members:
            #         if m['member_id'] == BOT_ID:
            #             if not m['is_admin']:
            #                 return 'я не админ в этой конфе и не могу здесь кикать людей.\nлучше создай обычный опрос (альф опрос "кикнуть пидара?")'
            #             break

            kick_id = parseid.unknown(match[5])

            # TODO: перенести в другую команду
            team = chat.get("team", [])
            if kick_id in team:
                return 'нельзя кикнуть админа'

            if user['id'] in team:
                try:
                    api.vk.messages.removeChatUser(chat_id=chat_id, member_id=kick_id)
                    return
                except Exception as e:
                    return 'не удалось кикнуть пидораса из конфы'

            if not chat.get("demos"):
                return "у этой конфы нет возможности кикать людей по голосованию"

            if kick_id == BOT_ID:
                kick_id = user['id']
            elif kick_id is not None:
                poll_title = f"кик https://vk.com/{'id' if kick_id < 0 else 'club'}{kick_id}"
            else:
                return "запрошенного пользователя не существует"

            chat_title = None

        elif match[6]:
            if match[7]:
                if user['id'] != ADMIN:
                    return 'ты не можешь менять название в этой конфе.'
                else:
                    chat_title = match[8] if match[7] else match[6]
                    database.chats.update_one(
                        {'_id': chat_id},
                        {'$set': {
                            'title': chat_title,
                            'static': True
                        }
                        },
                        upsert=True),
                    if message["title"] != chat_title:
                        api.vk.messages.editChat(
                            chat_id=chat_id,
                            title=chat_title
                        )

                    raid = database.raids.find_one({"_id": chat_id, "active": True})
                    if raid and chat_title != raid['title']:
                        database.raids.update_one({'_id': raid['_id']}, {'$set': {'title': chat_title}})

                    return 'название изменено'

            chat_title = match[6]
            kick_id = None
            poll_title = f'установить другое название конфы'
            #на <<{chat_title}>>'

        else:
            kick_id = None
            chat_title = None
            # poll_title = match[1]
            poll_title = "без названия" if match[1] else None

        # создание опроса
        if poll_title:
            if match[2] and match[2].isdigit() and int(match[2]) > 100:
                answer = 'как блять проголосовать в опросе может человек больше, чем количество участников в конфе? ты даун?'
                return answer

            users_amount = message['users_count'] - 1
            if not match[2]:
                voices_req = int(users_amount * 0.15)
                if voices_req < 2:
                    voices_req = 2
            else:
                voices_req = int(users_amount * (int(match[2]) / 100))
                if voices_req < 2:
                    return f'запрашиваемого числа голосов ({voices_req}) недостаточно для проведения опроса'

            user_poll = {
                '_id': get_new_id("polls"),
                'chat': chat_id,
                'owner': user['id'],
                'result_on_cancel': True,
                'title': "без названия",
                'required': voices_req,
                'voices': [],
                'yes': 0,
                'no': 0
            }

            if poll_title:
                user_poll["title"] = poll_title

            if kick_id is not None:
                user_poll["voices"].extend([kick_id, user["id"]])
                user_poll["yes"] = 1
                user_poll["no"] = 1
                user_poll["result_on_cancel"] = False
                user_poll["kick"] = kick_id

            if chat_title is not None:
                user_poll["voices"].append(user["id"])
                user_poll["yes"] = 1
                user_poll["result_on_cancel"] = False
                user_poll["chat_title"] = chat_title

            database.polls.insert_one(user_poll)

            answer = '{0} голосование запущено под номером {1}\nнеобходим{2} {3} голос{4}'.format(
                     user['first_name'].lower(),
                     user_poll['_id'],
                     word_end(voices_req, '', 'о', 'о'),
                     voices_req,
                     word_end(voices_req, '', 'а', 'ов'))

            return answer

        # голосование в существующем опросе
        if match[3]:
            req_poll = database.polls.find_one({"_id": int(match[3])})

            if not req_poll:
                return 'введённого опроса не существует'
            elif req_poll["chat"] != chat_id:
                return 'ты не можешь голосовать в этом опросе'

            if match[4]:
                if match[4] == 'отмена':
                    if req_poll['owner'] == user['id'] or user['id'] == ADMIN:
                        answer = '%s голосование отменено' % user['first_name'].lower()
                    else:
                        answer = '%s это не твой опрос, куда ты лезешь, дебил сука ёбаный?' % user['first_name'].lower()
                        return answer

                elif not user['id'] in req_poll['voices']:
                    if match[4] in ('да', 'ага', '+'):
                        incrementing_value = 'yes'

                    elif match[4] in ('не', 'нет', '-'):
                        incrementing_value = 'no'

                    else:
                        answer = 'ответ не распознан\nголосовать можно при помощи команд "альф опрос да" или "альф опрос не"'
                        return answer

                    req_poll = database.polls.find_one_and_update(
                        {'_id': req_poll["_id"]}, {
                            '$push': {'voices': user['id']},
                            '$inc': {incrementing_value: 1},
                        }, return_document=ReturnDocument.AFTER
                    )

                    answer = "%s твой голос учтён" % user['first_name'].lower()

                else:
                    answer = "%s ты уже голосовал" % user['first_name'].lower()
                    return answer

                if len(req_poll['voices']) >= req_poll['required'] or (match[4] == 'отмена' and req_poll["result_on_cancel"] is True):
                    answer += '\nголосование {} окончено\n{}'.format(
                        str(req_poll['_id']),
                        self.result_string(req_poll,
                            "большинство респондентов проголосовало положительно",
                            "большинство респондентов проголосовало отрицательно",
                            "респонденты не смогли прийти к единому мнению"
                        )
                    )

                    if req_poll['yes'] > req_poll['no']:
                        kick_id = req_poll.get('kick')
                        if kick_id is not None:
                            try:
                                api.vk.messages.removeChatUser(chat_id=chat_id, member_id=kick_id)
                            except:
                                pass
                            database.chats.update_one(
                                {'_id': chat_id},
                                {'$push': {'banned': kick_id}}
                            )
                            answer += '\nпидорас кикнут из конфы'

                        chat_title = req_poll.get('chat_title')
                        if chat_title is not None:
                            database.chats.update_one(
                                {'_id': chat_id},
                                {'$set': {
                                    'title': chat_title,
                                    'static': True
                                }
                                },
                                upsert=True),
                            if message["title"] != chat_title:
                                api.vk.messages.editChat(
                                    chat_id=chat_id,
                                    title=chat_title
                                )

                            raid = database.raids.find_one({"_id": chat_id, "active": True})
                            if raid and chat_title != raid['title']:
                                database.raids.update_one({'_id': raid['_id']}, {'$set': {'title': chat_title}})

                        invite_id = req_poll.get('invite')
                        if invite_id is not None:
                            api.vk.messages.unpin(peer_id=2000000000 + chat_id, message_id=req_poll['message_id'])
                            try:
                                api.vk.messages.addChatUser(chat_id=chat_id, user_id=invite_id)
                                answer = None
                            except:
                                answer = 'хуй я добавлю его, этот дебил либо не у меня в друзьях, либо уже в конфе, либо сам ливнул из конфы'

                    database.polls.delete_one({"_id": req_poll["_id"]})

                return answer

            else:
                answer = '''{0}: "{1}"

количество голосов: {2}
необходимо голосов: {3}
положительных ответов: {4}
отрицательных ответов: {5}

суммарный результат {6}'''.format(
                    req_poll['_id'],
                    req_poll['title'],
                    len(req_poll['voices']),
                    req_poll['required'],
                    req_poll['yes'],
                    req_poll['no'],
                    self.result_string(req_poll, "положительный", "отрицательный", "нейтральный"))

                return answer

        chat_polls = database.polls.find({"chat": chat_id})

        if chat_polls.count() == 0:
            return 'в этой конфе пока ни одного опроса'

        answer = "список опросов в конфе:\n"
        for p in chat_polls:
            answer += '\n{}{} "{}": {} ({}/{})'.format(
                p['_id'], ('!' if p["result_on_cancel"] is False else ':'),
                p['title'][:40], self.result_string(p, '+', '-', '~'), len(p['voices']), p['required'])

        return answer
