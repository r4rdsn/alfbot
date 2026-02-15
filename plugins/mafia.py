from utils.pluginsystem.types import Defined
from games import perform_stage_cycle, GROUP_ID, word_end
from pymongo import ReturnDocument
from db import database, get_new_id
from utils import parseid

from api import vk, vk_session
import random
import vk_api
from time import time
from datetime import timedelta


class mafia(Defined):
    exp = (r'маф(?:ия)?'
           r'(?:\s'
               r'(?:'
                  r'(?:н(?:(?:ов(?:ая|ый))?|(?:ачать))\s(\d+)(?:\s(\w+))?(?:\s(.+))?)|'  # match[0], match[1], match[2]
                  r'(?:(\d+)\s(?:(\+|да|я)|(-|не)))|'                                    # match[3], match[4], match[5]
                  r'(?:зарядить\s(\S+))|'                                                # match[6]
                  r'([0-9 ]+)|'                                                          # match[7]
                  r'(?:(раз)?бан\s(\S+))|'                                               # match[8], match[9]
                  r'(время)|(список)'                                                    # match[10], match[11]
           r'))?'
           r'(?:$|\s)')
    name = "мафия"
    description = "показывает активные игры в мафию"
    full_desc = '''альф мафия - посмотреть все заявки на игру в конфе
альф мафия н <необходимое число игроков> <флаги> - создать в конфе заявку на игру с указанным числом игроков
альф мафия <номер заявки> - посмотреть информацию о заявке
альф мафия <номер заявки> <+/-> - вступить в игру или выйти из неё соответственно по номеру заявки
альф мафия <номера игроков> - сделать ход во время игры
альф мафия <бан/разбан> <ссылка на пользователя или его айди> - заблокировать или разблокировать соответственно пользователя от участия в играх, создаваемых тобой

доступные флаги для создания игры:
р - если активирован, то к игре смогут присоединяться рандомные люди из других конф.
н - если активирован, то в списке заявок вместо названия конфы будет отображён текст, который ты можешь указать при создании заявки после флагов.
для активирования флагов, просто напиши их буквы слитно на их месте в команде. если флаг не указан, то есть буква не написана, то он считается неактивированным.'''
    cat = 'games'
    hate_protected = True

    def main(self, args):
        match   = args[0]
        message = args[1]
        user    = args[2]
        chat_id = args[3]

        if match[3]:
            req = database.requests.find_one({
                '_id': int(match[3]),
                'command': 1,
                "$or": [{"chat": chat_id}, {"random": {"$exists": True}}]
            })

            if not req:
                return "игра под указанным айди не найдена"

            if database.games.find_one({'id': req['chat'], 'game': 1}):
                return 'в этой конфе уже идёт игра'

            player_ids = [p["id"] for p in req["players"]]

            player_dict = {
                "id": user['id'],
                "name": user['first_name'].lower() + ' ' + user['last_name'].lower()
            }

            if match[5]:
                if user['id'] not in player_ids:
                    return f"тебя нет в списке игроков заявки {req['_id']}"

                database.requests.update_one(
                    {'_id': req['_id']},
                    {"$pull": {
                        "players": player_dict,
                        "random": user['id']
                    }}
                )

                remaining = req['required'] - len(req['players']) + 1
                answer = "игрок https://vk.com/id{} вышел из игры {}\nдо начала игры осталось {} человек{}".format(
                    user['id'], req['_id'], remaining, word_end(remaining, '', 'а', ''))

                vk.messages.send(
                    peer_id=2000000000 + req["chat"],
                    message=answer,
                )

                if chat_id == req["chat"]:
                    return
                else:
                    return f"я удалил тебя из списка игроков заявки {req['_id']}"

            if user['id'] in player_ids:
                return "ты уже участвуешь в игре"

            owner_charges = database.charges.find_one(
                {"id": req["owner"],
                 "command": 1})

            if owner_charges and user['id'] in owner_charges.get("banned", []):
                return f"ты не можешь вступать в игры, созданные https://vk.com/id{req['owner']}"

            update_dict = {
                '$push': {'players': player_dict}
            }

            if req["time"] != 0:
                update_dict['$set'] = {'time': time() + 600}

            if chat_id != req["chat"]:
                if user["id"] in vk.friends.get().get("items", []):
                    update_dict['$push']['random'] = user['id']
                else:
                    return "тебя нет у меня в друзьях, я не смогу добавить тебя в конфу с этой игрой."

            result = database.requests.find_one_and_update(
                {"_id": req["_id"]}, update_dict,
                return_document=ReturnDocument.AFTER
            )

            answer = f"игрок https://vk.com/id{user['id']} вступил в игру {result['_id']}\n"

            if len(result["players"]) == result["required"]:
                database.requests.delete_one({"_id": result["_id"]})

                if len(result["players"]) == 1:
                    return 'игра начата!\n\nи сразу окончена! победа мирных жителей!\nтак как единственный игрок, оказавшись доном мафии в безлюдном городе, застрелил самого себя от скуки.\nроли были распределены следующим образом:\nдон: {link}\nмафия: {link}'.format(link='https://vk.com/id%d' % result["players"][0]["id"])

                post_id = result.get("post")
                if post_id is not None:
                    vk.wall.delete(owner_id=GROUP_ID, post_id=post_id)

                random_players = result.get("random")

                if random_players:
                    with vk_api.VkRequestsPool(vk_session) as pool:
                        user_adding = pool.method_one_param(
                            'messages.addChatUser',
                            key="user_id",
                            values=random_players,
                            default_values={"chat_id": result["chat"]}
                        )

                    if user_adding.error:
                        return "произошла ошибка при добавлении рандомов в конфу, игра не будет создана."

                players = result["players"]
                for p in players:
                    database.users.update_one({'_id': p['id']}, {'$set': {'played_mafia': time()}}, upsert=True)
                random.shuffle(players)

                role_ids = [p['id'] for p in players]

                usercount = len(role_ids)

                roles = [
                    ["мафия", max(usercount // 3, 1)],
                    ["медик", int(usercount >= 8)],
                    ["шлюха", int(usercount >= 8)],
                    ["шериф", 1],
                    ["мирный житель", 0],
                ]

                roles[4][1] = usercount - sum([r[1] for r in roles])

                curroles = [["дон", []]]

                for r in roles:
                    current = [r[0], []]
                    for i in range(r[1]):
                        player = random.choice(role_ids)
                        current[1].append(player)
                        role_ids.remove(player)
                    curroles.append(current)

                curroles[0][1].append(random.choice(curroles[1][1]))

                database.games.insert_one({
                    "game": 1,
                    "id": result["chat"],
                    "name": result["conf"],
                    "roles": curroles,
                    "day": 0,
                    "stage": -4,
                    "next": 0,
                    "over": False,
                    "order": players,
                    "don": [],
                    "poll":
                        {
                            "from": [],
                            "to": {}
                        },
                    "shots":
                        {
                            "from": [],
                            "to": []
                        },
                    "hadsex": [],
                    "played": [],
                    "isfound":
                        {
                            "mafia": 0,
                            "sheriff": 0
                        },
                    "random": random_players
                }
                )

                answer += '''игра начата!

в городе наступает ночь.
игрок, вытянувший карту дона мафии в ближайшее время ознакомится со своей ролью и получит дальнейшие инструкции.
каждый игрок с активной ролью получит от меня сообщение в эту ночь с описанием его роли. если ты не получишь сообщение к утру, то ты - мирный житель.

запомни порядок игроков для этой игры:
{}

помни о правилах:
1. все ходы, включая голосования и выстрелы проводятся исключительно по номерам игроков.
2. вышедшим из игры ("посаженным" или "убитым") игрокам запрещено писать в конфу любые сообщения по тематике текущей игры.
3. запрещено использовать любые доказательства своей роли. пытайся честно убедить игроков в своей роли.
4. всем игрокам запрещено переговариваться по тематике текущей игры в личных сообщениях. конечно, фальсифицировать факт подобного жульничества тяжело, но ты сам должен понимать, что игра в таком случае теряет смысл для всех игроков. 
5. запрещено переговариваться по теме игры во время игровой ночи и во время последней речи выбывающих игроков.
6. уважай других игроков
6.1. но пизди всем и каждому

удачной игры!'''.format(
"\n".join([f"{i}. [id{p['id']}|{p['name']}]" for i, p in enumerate(players)]))

            else:
                remaining = result['required'] - len(result['players'])
                answer += 'до начала игры осталось {} человек{}'.format(remaining, word_end(remaining, '', 'а', ''))

            vk.messages.send(
                peer_id=2000000000 + result["chat"],
                message=answer,
            )

            if chat_id == result["chat"]:
                return
            else:
                return 'ты вступил в игру {} в конфе "{}"'.format(result['_id'], result['name'][:40])

        if match[9]:
            banning_user = parseid.user(match[9])
            if not banning_user:
                return "данные пользователя введены в неверном формате (нужна ссылка или айди)"

            if match[8]:
                database.charges.update_one(
                    {"id": user["id"]},
                    {"$pull": {"banned": banning_user}},
                    upsert=True
                )

                return f'теперь https://vk.com/id{banning_user} сможет участвовать в играх "мафии", создаваемых тобой'

            database.charges.update_one(
                {"id": user["id"]},
                {"$push": {"banned": banning_user}},
                upsert=True
            )

            return f'https://vk.com/id{banning_user} добавлен в твой бан-лист и больше не сможет участвовать в играх "мафии", создаваемых тобой'

        if chat_id is None:
            player_game = database.games.find_one(
                {"order": {"$in": [{"id": user['id'], "name": user['first_name'].lower() + ' ' + user['last_name'].lower()}]}}
            )

            if not player_game:
                if message.get('from_telegram', False):
                    return 'для игры в мафию через телеграм можно использовать @mafia_host_bot'
                return 'ты не играешь сейчас в мафию.\nчтобы посмотреть, как начать игру, вводи "альф помощь мафия"'

            if match[7]:
                aim = list(map(int, match[7].split()))

                game_roles = player_game["roles"]

                if player_game["stage"] == -3 and user["id"] in game_roles[0][1]:
                    order = [player for player in aim if 0 <= player < len(player_game["order"])]

                    if not order:
                        return 'номера, указанные в приказе, не задействованы в игре. порядок игроков был отправлен ранее в конфу "%s"' % player_game["name"]

                    if len(order) < 2:
                        return "одного человека в приказе недостаточно. необходим порядок для как минимум двух игроков."

                    database.games.update_one(
                        {"_id": player_game['_id']},
                        {"$set": {"don": list(map(str, order))}}
                    )

                    perform_stage_cycle(player_game)
                    return

                if player_game["stage"] == 2:
                    return "ты можешь голосовать только в конфе " + player_game["name"]

                if user["id"] in player_game["played"]:
                    return "ты уже ходил в эту ночь"

                victim = aim[0]
                try:
                    victim_id = player_game["order"][victim]["id"]
                except (IndexError, TypeError):
                    victim_id = None

                if player_game["stage"] == 4 and user["id"] in game_roles[1][1]:
                    if user["id"] in player_game["shots"]["from"]:
                        return "ты уже стрелял в эту ночь."

                    database.games.update_one(
                        {"_id": player_game["_id"]},
                        {"$addToSet": {
                            "shots.to": victim,
                            "shots.from": user["id"]
                        }
                        }
                    )

                    return "выстрел произведён."

                elif player_game["stage"] == 5 and user["id"] in game_roles[0][1]:
                    cop_list = game_roles[4]

                    update_dict = {"$addToSet": {"played": user["id"]}}

                    if victim_id in cop_list[1]:
                        update_dict["$set"] = {"isfound.sheriff": 1}
                        answer = f"да, игрок под номером {aim[0]} - {cop_list[0]}."
                    else:
                        answer = "нет, не угадал."

                    database.games.update_one({"_id": player_game["_id"]}, update_dict)
                    return answer

                elif player_game["stage"] == 6 and user["id"] in game_roles[4][1]:
                    don_list = game_roles[0]
                    mafia_list = game_roles[1]

                    update_dict = {"$addToSet": {"played": user["id"]}}

                    if victim_id in mafia_list[1]:
                        if victim_id in don_list[1]:
                            update_dict["$set"] = {"isfound.mafia": 2}
                            victim_role = don_list[0]
                        else:
                            update_dict["$set"] = {"isfound.mafia": 1}
                            victim_role = mafia_list[0]
                        answer = f"да, игрок под номером {aim[0]} - {victim_role}."
                    else:
                        answer = "нет, не угадал."

                    database.games.update_one({"_id": player_game["_id"]}, update_dict)
                    return answer

                '''
                elif player_game["stage"] == 7 and user["id"] in game_roles[2][1]:
                    update_dict = {"$addToSet": {"played": user["id"]}}

                    if victim in player_game["shots"]["to"]:
                        update_dict["$set"] = {"shots.to": []}

                    database.games.update_one({"_id": player_game["_id"]}, update_dict)
                    return "ты лечишь игрока."

                elif player_game["stage"] == 8 and user["id"] in game_roles[3][1]:
                    database.games.update_one(
                        {"_id": player_game["_id"]},
                        {"$push": {"hadsex": (victim, victim_id)},
                         "$addToSet": {"played": user["id"]}}
                    )

                    return "ты замечательно проводишь эту ночь."
                '''

                return "у тебя нет никаких возможных ходов в это время"

            return "в мафию можно играть только в конфе."

        chat_game = database.games.find_one({"id": chat_id, "game": 1})

        if match[7]:
            if not chat_game:
                req = database.requests.find_one({
                    "_id": int(match[7].split()[0]),
                    "$or": [{"chat": chat_id}, {"random": {"$exists": True}}],
                    "command": 1
                })
                if req:
                    return '{}: {} игрок{} из {} (создана https://vk.com/id{} - {} мин){}\nназвание игры: "{}"\nсписок игроков{}'.format(
                        req["_id"],
                        len(req["players"]),
                        word_end(len(req["players"]), '', 'а', 'ов'),
                        req["required"],
                        req["owner"],
                        (int(timedelta(seconds=req["time"] - time()).total_seconds() // 60) + 1 if req["time"] != 0 else '∞'),
                        (" - с рандомами" if req.get("random") is not None else ""),
                        req["name"],
                        (":\n" + "\n".join(["https://vk.com/id%(id)d - %(name)s" % p for p in req["players"]]) if req["players"] else " пуст")
                    )

                return 'игры в этой конфе ещё нет.\nчтобы посмотреть, как начать игру, вводи "альф помощь мафия"'

            if user["id"] not in [(p["id"] if p is not None else p) for p in chat_game["order"]]:
                return "ты мёртв и не можешь голосовать"

            if chat_game["stage"] == 2 and user["id"] not in chat_game["poll"]["from"] and user["id"] not in [p[1] for p in chat_game["hadsex"]]:
                victim = int(match[7].split()[0])

                database.games.update_one(
                    {"_id": chat_game ["_id"]},
                    {"$addToSet": {"poll.from": user["id"]},
                     "$inc": {"poll.to.%d" % victim: 1}}
                )
                return
            else:
                return "сейчас ты не можешь голосовать."

        if match[0]:
            """charges = database.charges.find_one(
                {"id": user["id"],
                 "count": 1,
                 "command": 1})

            if charges is None and user["id"] != ADMIN:
                return '''у тебя недостаточно зарядов для мафии
ты можешь посмотреть их цену за алькоины по команде "альф деньги магазин"'''"""

            if chat_game:
                return "игра в мафию в этой конфе уже идёт"

            required = int(match[0])

            if required < 1:
                return "минимальное число игроков для игры в мафию 1"
            if 10 < required < 100:
                return "максимальное число игроков для игры в мафию 10"

            conf_length = len(vk.messages.getChatUsers(chat_id=chat_id))
            if match[1] is None and required >= conf_length:
                return "не может быть игроков в мафию больше чем участников в конфе"

            new_id = get_new_id("requests")

            request_dict = {
                "_id": new_id,
                "chat": chat_id,
                "name": message["title"],
                "conf": message["title"],
                "players": [
                    {
                        "id": user['id'],
                        "name": user['first_name'].lower() + ' ' + user['last_name'].lower()
                    }
                ],
                "command": 1,
                "required": required,
                "time": time() + 600,
                "owner": user["id"]
            }

            if new_id % 100 == 0 or (new_id & (new_id - 1)) == 0:
                request_dict["time"] = 0

                repost_message = None
                if new_id == 200:
                    repost_message = "уже второй гет взят, невероятно! присоединяйтесь к нашему мафиозному сообществу, у нас лампово"
                elif new_id == 256:
                    repost_message = "с этого момента я считаю юбилейными ещё и айди заявок, являющиеся степенями двойки. а хули? красивое число - заявка номер 100000000₂. гот ит?"
                elif new_id == 300:
                    repost_message = "детектим даунов по преколам в комментариях. давайте, шутники, вываливайте всё что у вас есть"
                elif new_id == 400:
                    repost_message = "я должен признаться, эти сообщения к репостам написаны заранее ещё в марте но я всё равно вам всем благодарен"
                elif new_id == 512:
                    repost_message = "ахуеть, уже полкасаря заявок. честно говоря, не думал, что до такого дойдёт, но хорошо, что я оказался неправ. поздравляю игроков заявки 1000000000₂ с взятием гета, надеюсь вы хорошо проведёте время!"
                elif new_id == 1024:
                    repost_message = "респект таким пацанам, которые даже во время гражданской войны не перестают играть в мафию, и замечательно проводить время. спасибо! не забывайте вступать в наш интеллектуальный клуб!"

                if repost_message is not None:
                    post_id = vk.wall.post(owner_id=GROUP_ID, from_group=1, message=f"только что была создана юбилейная заявка на игру {new_id}!\nона не будет удалена до тех пор, пока в ней не соберётся необходимое количество игроков.")["post_id"]
                    vk.wall.repost(object=f"wall{GROUP_ID}_{post_id}", message=repost_message)

            if match[1]:
                # if 'н' in match[1] and match[2]:
                #     request_dict["name"] = match[2].lower()

                if 'р' in match[1]:
                    request_dict["random"] = []

                    """
                    if 'п' in match[1]:
                        group_message = '''[id{userid}|{name}] создал игру в "мафию" номер {id}!
необходимо игроков: {req}
для того, чтобы присоединиться, введи мне команду "альф маф {id} +".
помни, что у тебя ограниченное время - заявка на игру будет удалена вместе с этим постом через 10 минут неактивности.'''.format(
                        userid=user["id"], name=username, req=required, id=new_id, game=request_dict["name"], conf=message["title"])

                        post_id = vk.wall.post(owner_id=GROUP_ID, from_group=1, message=group_message)["post_id"]
                        request_dict["post"] = post_id
                    """

            database.requests.insert_one(request_dict)

            return f'''заявка на создание игры создана под номером {new_id}. необходимо игроков: {required}
для того чтобы вступить в игру вводи команду: альф маф {new_id} +
она будет автоматически удалена через 10 минут неактивности.'''

        if match[6]:
            chargeid = parseid.user(match[6])

            database.charges.insert_one(
                {"id": chargeid,
                 "count": 1,
                 "command": 1,
                 "banned": []})

            return f"пользователю https://vk.com/id{chargeid} выдан доступ на использование мафии"

        if match[10]:
            users = vk.messages.getChatUsers(chat_id=chat_id, fields='.')
            users_mafia = []
            for u in users:
                db_info = database.users.find_one({'_id': u['id']})
                if db_info:
                    played_mafia = db_info.get('played_mafia')
                    if played_mafia is not None:
                        users_mafia.append((u, played_mafia))

            if not users_mafia:
                return 'в этой конфе ещё ни разу не играли в мафию.\nвведи команду "альф помощь мафия" для справки по созданию игры.'

            return '\n'.join(['{name} (https://vk.com/id{id}) - {time} минут'.format(
                   name=(u[0]['first_name'] + ' ' + u[0]['last_name']).lower(), id=u[0]['id'],
                   time=int(timedelta(seconds=time() - u[1]).total_seconds() // 60)) for u in users_mafia])

        game = database.games.find_one({"id": chat_id, "game": 1})
        if game:
            if match[11]:
                return "\n".join([f"{i}. " + ("%s (https://vk.com/id%d)" % (p["name"], p["id"]) if p is not None else "выбыл из игры") for i, p in enumerate(game["order"])])
            else:
                return "игра в мафию в этой конфе уже идёт"

        mafia_requests = database.requests.find({
            "$or": [{"chat": chat_id}, {"random": {"$exists": True}}],
            "command": 1
        })

        if not mafia_requests.count():
            return 'в этой конфе нет заявок на игру\nчтобы узнать, как её создать, введи "альф помощь мафия"'

        return "заявки на игру в этой конфе:\n" + "\n".join([
            "{}: {} игрок{} из {} (создана https://vk.com/id{} - {} мин){}".format(
                req["_id"],
                len(req["players"]),
                word_end(len(req["players"]), '', 'а', 'ов'),
                req["required"],
                req["owner"],
                (int(timedelta(seconds=req["time"] - time()).total_seconds() // 60) + 1 if req["time"] != 0 else '∞'),
                (" - с рандомами" if req.get("random") is not None else "")
            ) for req in mafia_requests
        ])
