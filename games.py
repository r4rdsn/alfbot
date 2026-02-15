from pymongo import ReturnDocument
from db import database, get_new_id
from api import vk, vk_session

import vk_api
from time import time
import string


GROUP_ID = -141410451


def word_end(n, s1, s2, s3):
    if n % 10 == 1:
        return s1
    if 2 <= n % 10 <= 4 and not 12 <= n <= 14:
        return s2
    return s3


stage_info = {
    -3: {
        "time": 60,
        "role": 0,
        "message": "",
        "message_private": '''доброй ночи, дон мафии.
ты играешь следующей командой мафии:
${mafialist}

сейчас тебе нужно отдать приказ своим коллегам, написав предполагаемый порядок убийства игроков через пробел командой "альф маф <порядок игроков>".
помни, что если кто-то из членов команды выстрелит не в того игрока, или не выстрелит вовсе, для всех членов команды мафии будет зафиксирован промах.

также каждую ночь, в те моменты, когда я пишу в конфу "${confname}", что дон мафии просыпается, тебе предстоит пытаться найти шерифа командой "альф маф <номер игрока>" мне в лс, и я буду подтверждать или опровергать твою догадку.'''
        },
    -2: {
        "time": 5,
        "role": 1,
        "message": '''дон засыпает. мафия получает приказ от дона и знакомится со своей ролью.''',
        "message_private": '''ты вытянул карту мафиози в конфе "${confname}".
состав вашей команды для текущей игры:
${mafialist}

${order}

каждую ночь, в те моменты, когда я пишу в конфу "${confname}", что мафия просыпается, тебе предстоит делать выстрелы в людей. будь внимателен, у тебя ограниченное время на выстрел, и если ты не успеешь его сделать в выделенное тебе время, то всей команде будет зафиксирован промах.'''
        },
    -1: {
        "time": 5,
        "role": 4,
        "message": '''мафия засыпает. просыпается шериф и знакомится со своей ролью.''',
        "message_private": '''доброй ночи, шериф.
тебе повезло получить ключевую роль для команды мирных жителей.
каждую ночь, в те моменты, когда я пишу в конфу "${confname}", что шериф просыпается, тебе предстоит пытаться найти членов мафии командой "альф маф <номер игрока>" мне в лс, и я буду подтверждать или опровергать твою догадку.'''
        },
    0:  {
        "time": 30,
        "message": '''доброе утро город!
этой ночью мафия выстрелила в игрока под номером ${shot}.
у истекающего кровью игрока есть ${time}, чтобы попрощаться с жизнью и с городом.''',
        },
    1:  {
        "time": 180,
        "message": '''${peaceful_night}идёт день ${day}.
время общего обсуждения! у города есть ${time}, чтобы решить, за кого они проголосуют сегодняшним вечером. время пошло!

а я напомню порядок игроков:
${players}''',
        },
    2:  {
        "time": 30,
        "message": '''хватит базарить, город, пришло время голосования!
голосуй за номер игрока, которого ты хотел бы видеть за решёткой, при помощи команды "альф маф <номер>". у тебя ${time}, чтобы принять решение

а я напомню порядок игроков:
${players}''',
        },
    3:  {
        "time": 30,
        "message": '''по итогу голосования на бутылку присаживается игрок под номером ${jailed}, у которого есть ${time}, чтобы передать последние слова городу.''',
        },
    4:  {
        "time": 12,
        "message": 'город засыпает, но мафиози не смыкают глаз, готовясь к выстрелу.',
        },
    5:  {
        "time": 17,
        "message": 'мафия уходит под покров ночи, за исключением дона, который прямо сейчас попытается найти шерифа.',
        },
    6:  {
        "time": 17,
        "message": 'дон мафии удаляется в след за остальной командой мафии, но его заменяет сам шериф, который также совершает свою проверку.',
        }
}


def night_message(game, mafia_missed):
    sex_victim = game["hadsex"]
    leaked_roles = game["isfound"]

    if game["day"] == 0 or not mafia_missed:
        night_message = ""
    else:
        night_message = """доброе утро город!
этой ночью обошлось без смертей, так как на этот раз мафия промахнулась.\n"""

    '''
    if leaked_roles["sheriff"] == 1:
        night_message += "дон узнал имя шерифа.\n"
    if leaked_roles["mafia"] == 1:
        night_message += "шериф узнал имя мафии.\n"
    elif leaked_roles["mafia"] == 2:
        night_message += "шериф узнал имя дона мафии.\n"
    '''

    if sex_victim and sex_victim[0][1] is not None:
        night_message += "игрок под номером %d был так занят ёблей с проституткой, что не сможет принять участие в сегодняшнем голосовании.\n" % sex_victim[0][0]

    return night_message


def format_message(message, game, stage, mafia_missed, criminal):
    template = string.Template(message)
    if '${mafialist}' in message:
        mafialist = "\n".join([("[id%d|%s]" % (maf_id, next(p for p in game["order"] if p is not None and p["id"] == maf_id).get("name"))) +
                    (" - " + game["roles"][0][0] if maf_id in game["roles"][0][1] else "")
                    for maf_id in game["roles"][1][1]])
    else:
        mafialist = ""

    return template.safe_substitute(
        time='%d %s%s' % (
            (stage["time"] // 60, "минут", word_end(stage["time"] // 60, 'а', 'ы', ''))
            if stage["time"] / 60 == stage["time"] // 60 else
            (stage["time"], "секунд", word_end(stage["time"], 'а', 'ы', ''))),
        mafialist=mafialist,
        confname=game["name"],
        order=("дон отдаёт тебе следующий приказ: " + " ".join(game["don"]) + "\nименно в таком порядке тебе предстоит убивать людей, чтобы не промахнуться."
                if game.get("don") else "дон не отдал приказа."),
        shot=(game["shots"]["to"][0] if mafia_missed is False else ""),
        day=game["day"],
        peaceful_night=night_message(game, mafia_missed),
        jailed=criminal,
        players="\n".join([f"{i}. " + ("%s (https://vk.com/id%d)" % (p["name"], p["id"]) if p is not None else "выбыл из игры") for i, p in enumerate(game["order"])])
    )


def goto_next_stage(game):
    new_stage = database.games.find_one_and_update(
        {"_id": game['_id']},
        {"$inc": {"stage": 1},
         "$set": {"next": time() + stage_info[game["stage"] + 1]["time"]}
         },
        return_document=ReturnDocument.AFTER)

    return new_stage


def restart_cycle(game):
    new_stage = database.games.find_one_and_update(
        {"_id": game["_id"]},
        {"$set":
            {"stage": 0,
             "next": time() + stage_info[0]["time"]},
         "$inc": {"day": 1}
         },
        return_document=ReturnDocument.AFTER)

    return new_stage


def perform_stage_cycle(game, restart=False):
    if restart:
        new_stage = restart_cycle(game)
    else:
        new_stage = goto_next_stage(game)

    mafia_shots = new_stage["shots"]
    criminal, mafia_missed = None, None

    if new_stage["stage"] == 0:
        if len(mafia_shots["to"]) != 1 or \
           len(mafia_shots["from"]) != len([m for m in new_stage["roles"][1][1] if m in [(p["id"] if p is not None else p) for p in game["order"]]]):
            mafia_missed = True
            new_stage = goto_next_stage(new_stage)
        else:
            mafia_missed = False

    elif new_stage["stage"] == 1:
        mafia_missed = False

    elif new_stage["stage"] == 3:
        jail_candidates = new_stage["poll"]["to"]

        if not jail_candidates:
            new_stage = goto_next_stage(new_stage)
        else:
            most_voted = max(jail_candidates.values())
            gunplay = [k for k in jail_candidates if jail_candidates.get(k) == most_voted]
            if len(gunplay) != 1:
                new_stage = goto_next_stage(new_stage)
            else:
                criminal = int(gunplay[0])

    current_stage = stage_info[new_stage["stage"]]
    message = current_stage.get("message")
    message_private = current_stage.get("message_private")

    template = format_message(message, new_stage, current_stage, mafia_missed, criminal)

    if message_private:
        template_private = format_message(message_private, new_stage, current_stage, mafia_missed, criminal)

        try:
            with vk_api.VkRequestsPool(vk_session) as pool:
                pool.method_one_param('messages.send',
                    key="peer_id",
                    values=new_stage["roles"][current_stage["role"]][1],
                    default_values={"message": template_private}
                )

        except:
            try:
                vk.messages.send(
                    peer_id=2000000000 + new_stage["id"],
                    message="игра окончена по причине того, что я не смог отправить сообщение одному из игроков.\nроли были распределены следующим образом:\n""" + "\n".join(
                        [role[0] + ": " + ", ".join(
                            ["https://vk.com/id%d" % i for i in role[1]]
                        )
                            for role in new_stage["roles"]]
                    )
                )

                random_players = new_stage.get("random")

                if random_players:
                    with vk_api.VkRequestsPool(vk_session) as pool:
                        pool.method_one_param('messages.removeChatUser',
                            key="user_id",
                            values=random_players,
                            default_values={"chat_id": new_stage["id"]}
                        )
            except:
                pass
            finally:
                database.games.delete_one({"_id": new_stage["_id"]})
                return

    if new_stage["stage"] == 0:
        mafia_victim = new_stage["shots"]["to"][0]

        database.games.update_one(
            {"_id": new_stage["_id"]},
            {"$unset": {"order.%d" % mafia_victim: 1}}
        )

    elif new_stage["stage"] == 3:
        database.games.update_one(
            {"_id": new_stage["_id"]},
            {"$unset": {"order.%d" % criminal: 1}}
        )

    elif new_stage["stage"] == 4:
        database.games.update_one(
            {"_id": new_stage["_id"]},
            {"$set":
                {
                    "poll.from": [],
                    "poll.to": {},
                    "shots.from": [],
                    "shots.to": [],
                    "hadsex": [],
                    "played": [],
                    "isfound.mafia": 0,
                    "isfound.sheriff": 0
                },
             }
        )

    if message:
        try:
            vk.messages.send(
                peer_id=2000000000 + new_stage["id"],
                message=template
            )
        except:
            database.games.delete_one({"_id": new_stage["_id"]})


def game_watchdog():
    while True:
        curtime = time()

        overtime = list(database.requests.find(
            {"time": {"$lte": curtime, "$ne": 0},
             "post": {"$exists": True}}
        ))

        if overtime:
            with vk_api.VkRequestsPool(vk_session) as pool:
                pool.method_one_param('wall.delete',
                                      key="post_id",
                                      values=[r["post"] for r in list(overtime)],
                                      default_values={"owner_id": GROUP_ID}
                )

        database.requests.delete_many(
            {"time": {"$lte": curtime, "$ne": 0}}
        )

        database.raids.delete_many(
            {"time": {"$lte": curtime},
             "active": False}
        )

        active_games = list(database.games.find(
            {"next": {"$lte": curtime}}
        ))

        for game in active_games:
            if game["game"] == 0:
                if not game["alert"]:
                    try:
                        vk.messages.send(message="до конца игры осталась минута!\nиграет " + game["name"],
                                         peer_id=2000000000 + game['id'])
                        database.games.update_one(
                            {"_id": game["_id"]},
                            {"$set": {"alert": 1,
                                      'next': time() + 60}})
                    except:
                        database.games.delete_one({"_id": game['_id']})
                else:
                    if not database.stats.find_one({"id": game['owner']}):
                        database.stats.insert_one({
                            "id": game['owner'],
                            "game": 0,
                            "points": 0,
                            "win": 0,
                            "total": 1
                        })
                    else:
                        database.stats.update_one(
                            {"id": game['owner'],
                             "game": 0},
                            {"$inc": {"total": 1}})

                    try:
                        vk.messages.send(message="игра окончена!\n%s проёбывает игру, загаданное слово было %s" % (game['name'], game['word']),
                                         peer_id=2000000000 + game['id'])
                    except:
                        pass
                    finally:
                        database.games.delete_one({"_id": game['_id']})

            elif game["game"] == 1:
                if game["over"]:
                    vk.messages.send(
                        peer_id=2000000000 + game["id"],
                        message="время обсуждения подошло к концу! уёбывайте из этой конфы!"
                    )
                    with vk_api.VkRequestsPool(vk_session) as pool:
                        pool.method_one_param('messages.removeChatUser',
                        key="user_id",
                        values=game["random"],
                        default_values={"chat_id": game["id"]}
                    )

                    database.games.delete_one({"_id": game["_id"]})

                else:
                    player_ids = [(p["id"] if p is not None else p) for p in game["order"]]
                    mafia_list = [m for m in game["roles"][1][1] if m in player_ids]
                    if not mafia_list or len(mafia_list) >= len([p for p in player_ids if p is not None and p not in mafia_list]):
                        last_message = "игра окончена! победа " + ("мафиози" if mafia_list else "мирных жителей") + "!\nроли были распределены следующим образом:\n""" + "\n".join(
                            [role[0] + ": " + ", ".join(
                                ["https://vk.com/id%d" % i for i in role[1]]
                            )
                                for role in game["roles"]])

                        random_players = game.get("random")

                        if random_players:
                            database.games.update_one(
                                {"_id": game["_id"]},
                                {"$set": {"over": True,
                                          "next": time() + 90}}
                            )

                            last_message += "\nу рандомов есть полторы минуты, чтобы обсудить катку с другими игроками, прежде чем они будут исключены из конфы."

                        else:
                            database.games.delete_one({"_id": game["_id"]})

                        vk.messages.send(
                            peer_id=2000000000 + game["id"],
                            message=last_message
                        )

                        continue

                    if game["stage"] == 6:
                        restart = True
                    else:
                        restart = False

                    perform_stage_cycle(game, restart=restart)
