from config import *


class Plugin:
    extra = ""
    exp = ""
    name = ""
    description = ""
    full_desc = ""
    permission = []
    chat_only = False
    filename = ""
    dev = False
    sentiment = 1
    petuch_protected = False
    hate_protected = False
    cat = None
    protect = True

    def main(self, args):
        return


class Exception(Plugin):
    pass


class Defined(Plugin):
    extra = TRIGGER + r"\s"


class Uncertain(Plugin):
    pass


category = {
    'utils': ('утилиты', 'могут быть полезны для узкого круга лиц'),
    'random': ('рандом', 'выдают рандомную хуйню'),
    'chats': ('конфы', 'имеют смысл только в конфочах'),
    'pics': ('картинки', 'генерируют мемные картинки'),
    'service': ('сервис', 'команды для самого взаимодействия с альфом'),
    'games': ('игори', 'веселые в определённой компании')
}
