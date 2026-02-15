from config import *
from utils.pluginsystem.types import *

import random


class bothelp(Defined):
    exp = r'(помощь|команды)(?:\s(\w+))?(?:$|\s)'
    name = 'помощь'
    description = 'этот текст'
    cat = 'service'

    hate_protected = True
    protect = False

    def main(self, args):
        match = args[0]

        if not match[1]:
            first_arrow_amount = random.randint(0, 33)
            second_arrow_amount = random.randint(0, 33)

            cats = sorted(filter(lambda c: c[0] and c[1], category.values()))

            return '''это инструкция ко мне, которую написал мой батя (https://t.me/r4rdsn):\n
знакомься, альфбот - всратый чат бот, которого мы заслужили.
в лс бот отвечает на все сообщения, в конфах к боту можно обратиться, добавив "альф" в любой части сообщения.
если бот не отвечает на сообщение, то его доёбывает капча. попробуй повторно отправить это сообщение боту через пару секунд.
если бот не добавляет в друзья автоматически, используй команду "альф добавь".\n
команды к боту делятся на категории, перечисленные ниже. для того чтобы получить расширенную информацию о категории или команде, ты должен вводить её после "альф помощь".
\n{}\n{}\n{}'''.format(
                '⇓' * first_arrow_amount + '↓' + '⇓' * (34 - first_arrow_amount),
                '\n'.join(['· ' + ' - '.join(c) for c in cats]),
                '⇑' * second_arrow_amount + '↑' + '⇑' * (34 - second_arrow_amount))

        for ckey, cval in category.items():
            if match[1] == cval[0]:
                commands = ['· %s - %s' % (p.name, p.description) for p in Defined.__subclasses__() if p.name and p.description and p.cat == ckey]
                return '\n'.join(commands) if commands else 'раздел пуст.'

        for p in Defined.__subclasses__():
            if match[1] == p.name:
                if p.full_desc:
                    return p.full_desc
                return 'нахуя тебе к этой команде расширенное описание? там только даун не разберётся'

        return 'такого раздела помощи не существует'
