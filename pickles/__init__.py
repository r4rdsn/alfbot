from os import walk
from os.path import splitext, getsize
from collections import deque
from decimal import Decimal

import pickle
import codecs

from utils.logger import logger


def read(filenames=list(walk("pickles"))[0][2]):
    docs_data = {}

    for file in filenames:
        ext = splitext(file)[1]
        if ext.endswith("py"):
            continue

        with open("pickles/" + file, 'rb') as f:
            file_data = pickle.load(f)
            docs_data[file] = file_data
            logger.debug("%s прочтён", file)

    return docs_data


def write(usages={}, filenames=list(walk("pickles"))[0][2]):
    for file in filenames:
        ext = splitext(file)[1]
        if ext.endswith("py"):
            continue

        with open("pickles/" + file, 'wb') as f:
            file_data = usages.get(file)

            if file_data is not None:
                pickle.dump(file_data, f)
                logger.debug("%s записан", file)

            else:
                logger.warn("%s не указан в списке использований", file)

    return True


class Pickles:
    def __init__(self):
        self.data = read()
        self.dict_to_attr()

    def dict_to_attr(self):
        self.last_message_id = self.data["cache.pk"]
        self.update_log = deque(self.data["update_log.pk"], maxlen=10)
        self.captcha = Decimal(self.data["captcha.pk"])
        self.letov = self.data["letov.pk"]
        self.dev = self.data["dev.pk"]
        self.chat_requests = self.data["chat_requests.pk"]
        self.botlist = self.data["botlist.pk"]
        self.wordbase = [codecs.open("base/words.txt", 'r', encoding="cp1251"), getsize("base/words.txt")]
        self.chat_count = self.data["chat_count.pk"]

    def attr_to_dict(self):
        self.data["cache.pk"] = self.last_message_id
        self.data["letov.pk"] = self.letov
        self.data["update_log.pk"] = list(self.update_log)
        self.data["captcha.pk"] = str(self.captcha)
        self.data["dev.pk"] = self.dev
        self.data["chat_requests.pk"] = self.chat_requests
        self.data["botlist.pk"] = self.botlist
        self.data["chat_count.pk"] = self.chat_count
        # self.data["cmd_stats.pk"] = self.cmd_stats
        # self.data["bad_words.pk"] = self.bad_words


pickles = Pickles()
