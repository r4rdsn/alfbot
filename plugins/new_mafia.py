from config import *
from utils.pluginsystem.types import Defined
from db import database

import random
from time import time
from bson.son import SON
from bson import Decimal128
from decimal import Decimal
from hashlib import md5
from uuid import uuid4


CRONES_TO_CHIPS = 10000


def word_end(n, s1, s2, s3):
    if n % 10 == 1 and n != 11:
        return s1
    if 2 <= n % 10 <= 4 and not 12 <= n <= 14:
        return s2
    return s3


def chips_string(chips, s1='ка', s2='ки', s3='ек'):
    return '%d фиш%s' % (chips, word_end(chips, s1, s2, s3))


class blackjack(Defined):
    exp = (r'(?:бд|бл[эе]кдж[еэ]к|21|очко)'
            r'(?:\s(?:'
                r'(-?\d+)|'
                r'(вс[ёе]|пас|ст[еэ]й)|'
                r'(ещ[ёе]|хит)|'
                r'(взять)|'
                r'(баланс(\sказино)?)|'
                r'(?:вывод\s(\d+)?)|'
                r'(дабл)'
            r'))?\b')
    name = "блекджек"
    description = 'показывает активную игру в блекджек'

    full_desc = '''цель блекджека - набрать больше очков, чем у меня, но не больше 21.
каждая карта с числом считается по её номиналу; король, валет, дама - по 10 очков; туз может считаться за 1 или 11 очков, на ситуационный выбор игрока. 
если у кого-то из нас стоимость начальных карт в сумме составляет 21 очко, такая ситуация называется блекджек - она означает мгновенную победу.
проигравший игрок теряет ставку, выигравший получает удвоенную ставку, блекджек оплачивается с коэффициентом 3 к 2.

альф блекджек <ставка> - начинает игру с заданной ставкой
при первой ставке я создаю отдельную колоду для игры с тобой из двух полных карточных колод. при нехватке карт, я создаю новую и мы продолжаем играть.
альф блекджек ещё - взять одну карту из колоды
альф блекджек всё - закончить раздачу карт и вскрыть мои карты
альф блекджек дабл - повысить ставку в два раза и взять только одну карту

альф трансфер казино <деньги> - обменивает алькроны на фишки'''
    cat = 'games'

    _first_balance = '1000'
    _min_bet = 100
    _ranks = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
    _suits = ['♣', '♥', '♦', '♠']

    def generate_deck(self):
        return [(rank, suit) for rank in self._ranks for suit in self._suits]

    def get_points(self, hand):
        points = [0, 0]
        for c in hand:
            if c[0].isdigit():
                points[0] += int(c[0])
            elif c[0] == 'A':
                if points[0] + 11 > 21:
                    points[0] += 1
                else:
                    points[1] += 1
            else:
                points[0] += 10
        return points

    def hand_string(self, hand):
        return ' '.join([c[0] + c[1] for c in hand])

    def points_variants(self, points):
        return (points[0] + points[1], points[0] + points[1] * 11)

    def points_string(self, hand, opened=True):
        if opened:
            points = self.get_points(hand)
        else:
            points = self.get_points(hand[:1])
        if points[1] > 0:
            return '%d/%d' % self.points_variants(points)
        else:
            return str(points[0])

    def game_info(self, deck, dealer_hand, bet, player_hand, dealer_opened=False, hash=None, code=None):
        return '''\
карт в колоде: {}
мои карты: {} ({})
ставка: {}
твои карты: {} ({}){}{}'''.format(
            len(deck),
            dealer_hand[0][0] + dealer_hand[0][1] + ' ?' if not dealer_opened and len(dealer_hand) == 2 else self.hand_string(dealer_hand),
            self.points_string(dealer_hand, opened=dealer_opened),
            chips_string(bet),
            self.hand_string(player_hand), self.points_string(player_hand),
            '\nхэш игры: ' + hash if hash else '',
            '\nсекретный код: ' + code if code else '')

    def restart_game(self, money, game, new_deck=[]):
        money = Decimal('{}'.format(abs(money)))
        database.games.update_one(
            {'_id': game['_id']},
            {'$set':
                {'deck': new_deck,
                 'player_hand': [],
                 'dealer_hand': [],
                 'bet': None,
                 'before_bet': None,
                 'cooldown': time() + int((money / game.get('before_bet', 20 * money)) * 20)}
             }
        )

    def end_game(self, user, money, game, new_deck=[]):
        self.change_user_money(user['_id'], money)
        self.restart_game(money, game, new_deck)

    def create_deck(self):
        deck = self.generate_deck() * 2
        random.shuffle(deck)
        return deck

    def get_card(self, deck):
        try:
            return deck, deck.pop(0)
        except IndexError:
            deck = self.create_deck()
            return deck, deck.pop(0)

    def change_user_money(self, user_id, money):
        database.users.update_one({'_id': user_id}, {'$inc': {'chips': money}})

    def change_casino_money(self, money):
        self.change_user_money(int(BOT_ID), money)

    def main(self, args):
        match   = args[0]
        # message = args[1]
        user    = args[2]
        # chat_id = args[3]

        alfuser = database.users.find_one({'_id': user['id'], 'chips': {'$exists': True}})
        if not alfuser:
            first_money = int(self._first_balance)
            database.users.update_one({'_id': user['id']}, {'$set': {'chips': first_money}})
            database.users.update_one({'_id': int(BOT_ID)}, {'$inc': {'chips': -first_money}})
            return '{} похоже ты впервые в моём казино! я перечислил на твой виртуальный баланс стартовые {}. чтобы ознакомиться с краткими правилами игры вводи "альф помощь блекджек"'.format(
                user['first_name'].lower(), chips_string(first_money))

        curgame = database.games.find_one({'game': 2, '_id': user['id']})

        if match[0]:
            bet = int(match[0])
            if abs(bet) > alfuser['chips']:
                return 'на твоём балансе недостаточно фишек. ты можешь обменять алькроны на фишки командой "альф трансфер казино <алькроны>"'

            if 0 <= bet < self._min_bet:
                return 'минимальная ставка - ' + chips_string(self._min_bet)

            casino_money = database.users.find_one({'_id': int(BOT_ID)})['chips']
            if bet > casino_money // 2:
                return 'в казино недостаточно денег. для того, чтобы пополнить счёт казино, сделай ставку на меня, указав в ней отрицательное количество фишек.'

            if not curgame:
                deck = self.create_deck()
                player_hand = []
                dealer_hand = []
                curgame = {
                    '_id': user['id'],
                    'game': 2,
                    'deck': deck,
                    'player_hand': player_hand,
                    'dealer_hand': dealer_hand,
                    'cooldown': 0,
                }
            elif curgame['player_hand'] or curgame['dealer_hand']:
                return 'ты уже играешь\n' + self.game_info(curgame['deck'], curgame['dealer_hand'], curgame['bet'], curgame['player_hand'])
            else:
                deck = curgame['deck']
                player_hand = curgame['player_hand']
                dealer_hand = curgame['dealer_hand']

            if time() < curgame.get('cooldown', 0):
                td = int(curgame['cooldown'] - time() + 1)
                return 'ты пока не можешь играть, жди %d секунд%s...' % (td, word_end(td, 'у', 'ы', ''))

            self.change_casino_money(abs(bet))
            self.change_user_money(user['id'], -abs(bet))

            for i in range(2):
                deck, card = self.get_card(deck)
                player_hand.append(card)

            for i in range(2):
                deck, card = self.get_card(deck)
                dealer_hand.append(card)

            code = str(uuid4())[-12:]
            hash = md5((code + self.hand_string(dealer_hand)).encode()).hexdigest()
            curgame.update({'bet': bet, 'before_bet': alfuser['chips'], 'code': code, 'hash': hash})

            curgame['deck'] = deck
            player_points = self.get_points(player_hand)
            if player_points[0] + player_points[1] * 11 == 21:
                prize = int(bet * 2.5)

                if dealer_hand[0][0] == 'A':
                    curgame['offer'] = True
                    database.games.update_one({'_id': curgame['_id']}, {'$set': curgame}, upsert=True)
                    return 'опа, да у тебя тут блекджек.\n' + self.game_info(deck, dealer_hand, bet, player_hand, hash=hash) + \
                           '\n\nзнаешь, я бы отдал тебе деньги, но у меня тут тоже намечается... хм, я предлагаю тебе взять обычный выигрыш в {} и в этом случае ты точно не проебёшь свои деньги. для этого вводи "альф блекджек взять". ну или и надейся что у меня нет блекджека, и ты выиграешь {}, хотя я очень сомневаюсь в этом.\n'.format(
                           chips_string(bet * 2), chips_string(prize))

                self.change_casino_money(-prize)
                if prize > 0:
                    self.change_user_money(alfuser['_id'], prize)
                self.restart_game(prize, curgame, deck)
                return 'ебать, у тебя выпал блекджек! поздравляем! ты выиграл {}\n'.format(chips_string(prize, s1='ку')) + \
                       self.game_info(deck, dealer_hand, bet, player_hand, True)

            dealer_points = self.get_points(dealer_hand)
            if dealer_points[0] + dealer_points[1] * 11 == 21:
                self.restart_game(bet, curgame, deck)
                return 'отсоси, у меня блекджек! ты въебал {}\n'.format(chips_string(bet, s1='ку')) + \
                       self.game_info(deck, dealer_hand, bet, player_hand, True)

            database.games.update_one({'_id': curgame['_id']}, {'$set': curgame}, upsert=True)
            return 'игра началась!\n' + self.game_info(deck, dealer_hand, bet, player_hand, hash=hash)

        made_double = False

        # дабл
        if match[7] and curgame and curgame['bet'] is not None:
            bet = curgame['bet']
            if bet > alfuser['chips']:
                return 'у тебя не хватает фишек на дабл'

            casino_money = database.users.find_one({'_id': int(BOT_ID)})['chips']
            if bet > casino_money // 2:
                return 'у казино не хватает фишек на дабл'

            self.change_user_money(user['id'], -abs(bet))
            curgame['bet'] = int(bet * 2)
            made_double = True

        # хит
        if (match[2] and curgame and curgame['bet'] is not None) or made_double:
            bet = curgame['bet']
            deck = curgame['deck']
            player_hand = curgame['player_hand']

            deck, card = self.get_card(deck)
            player_hand.append(card)

            points = self.get_points(player_hand)
            if points[0] + points[1] > 21:
                self.restart_game(bet, curgame, deck)
                return 'лошок, ты въебал {}\n'.format(chips_string(bet, s1='ку')) + \
                       self.game_info(deck, curgame['dealer_hand'], bet, player_hand, True)

            database.games.update_one(
                {'_id': curgame['_id']},
                {'$set':
                    {'deck': deck,
                     'player_hand': player_hand}
                 }
            )

            if not made_double:
                return 'ты взял карту\n' + self.game_info(deck, curgame['dealer_hand'], bet, player_hand)

        # стей
        if (match[1] and curgame and curgame['bet'] is not None) or made_double:
            bet = curgame['bet']
            deck = curgame['deck']
            dealer_hand = curgame['dealer_hand']

            while True:
                points = self.get_points(dealer_hand)

                score = points[0] + points[1]
                if score >= 17:
                    break

                score = points[0] + points[1] * 11
                if score >= 17:
                    break

                deck, card = self.get_card(deck)
                dealer_hand.append(card)

            player_points = self.points_variants(self.get_points(curgame['player_hand']))

            if curgame.get('offer'):
                database.games.update_one({'_id': curgame['_id']}, {'$unset': {'offer': True}})

            if score <= 21 and ((player_points[1] > 21 and score > player_points[0]) or score > player_points[1] or score == player_points[1] == 21):
                self.restart_game(bet, curgame, deck)
                return 'лошок, ты въебал {}\n'.format(chips_string(bet, s1='ку')) + \
                       self.game_info(deck, dealer_hand, bet, curgame['player_hand'], True, code=curgame['code'])

            elif score > 21 or score < player_points[0] or score < player_points[1] <= 21:
                if curgame.get('offer'):
                    database.games.update_one({'_id': curgame['_id']}, {'$unset': {'offer': True}})
                    prize = int(bet * 2.5)
                else:
                    prize = bet * 2
                self.change_casino_money(-prize)
                if prize > 0:
                    self.change_user_money(alfuser['_id'], prize)
                self.restart_game(prize, curgame, deck)
                return 'круто, ты выиграл {}!\n'.format(chips_string(prize, s1='ку')) + \
                       self.game_info(deck, dealer_hand, bet, curgame['player_hand'], True, code=curgame['code'])

            else:
                self.change_casino_money(-bet)
                if bet > 0:
                    self.change_user_money(alfuser['_id'], bet)
                self.restart_game(bet, curgame, deck)
                return 'у нас поровну, я отдаю тебе {}\n'.format(chips_string(bet, s1='ку')) + \
                       self.game_info(deck, dealer_hand, bet, curgame['player_hand'], True, code=curgame['code'])

        # договор
        if match[3] and curgame and curgame.get('offer'):
            database.games.update_one({'_id': curgame['_id']}, {'$unset': {'offer': True}})
            bet = curgame['bet']
            deck = curgame['deck']
            prize = bet * 2
            self.change_casino_money(-prize)
            if prize > 0:
                self.change_user_money(alfuser['_id'], prize)
            self.restart_game(prize, curgame, deck)
            return 'ты выиграл {}!\n'.format(chips_string(prize, s1='ку')) + \
                   self.game_info(deck, curgame['dealer_hand'], bet, curgame['player_hand'], True, code=curgame['code'])

        if match[4]:
            if match[5] and user['id'] == ADMIN:
                casino_money = database.users.find_one({'_id': int(BOT_ID)})
                return 'баланс казино ' + chips_string(casino_money['chips']) + '\nв алькронах: {:.2f}'.format(casino_money['crones'].to_decimal())
            return 'твой баланс ' + chips_string(alfuser['chips'])

        if match[6]:
            chips_price = int(match[6])
            if chips_price > alfuser['chips']:
                return 'у тебя нет таких денег еблан'

            crones_reward = Decimal(chips_price) / Decimal(CRONES_TO_CHIPS)
            if crones_reward < 1:
                return 'ты можешь запросить вывод только начиная от 1 ᾱ (ты запросил {} ᾱ для вывода)'.format(crones_reward)

            casino_money = database.users.find_one({'_id': int(BOT_ID)})
            if crones_reward > casino_money['crones'].to_decimal():
                return 'блять у меня нет столько алькрон'

            database.users.update_one({'_id': user['id']}, {"$inc": {"chips": -chips_price, "crones": Decimal128(crones_reward)}})
            database.users.update_one({'_id': int(BOT_ID)}, {'$inc': {'chips': chips_price, 'crones': Decimal128(-crones_reward)}})
            return 'деньги успешно перечислены в размере {} ᾱ'.format(crones_reward)

        if curgame and curgame['bet'] is not None:
            return self.game_info(curgame['deck'], curgame['dealer_hand'], curgame['bet'], curgame['player_hand'])

        top = tuple(database.users.aggregate([
            {"$group": {"_id": {"id": "$_id"}, "chips": {"$max": "$chips"}}},
            {"$project": {"_id": "$_id.id", "chips": 1}},
            {"$sort": SON([("chips", -1)])},
            {"$limit": 5}
        ]))

        return 'топ игроков:\n{}\n\nтвой баланс: {}\nдля информации по игре вводи "альф помощь блекджек"'.format(
            "\n".join(["{}. https://vk.com/id{} - {}".format(i, e["_id"], chips_string(e["chips"])) for i, e in enumerate(top[1:])]),
            chips_string(alfuser['chips']))
