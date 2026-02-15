from config import *
from utils.pluginsystem.types import Defined
from bson.objectid import ObjectId
from db import database


class database_config(Defined):
    exp = r'(?:баз[аы])(?:\s(\S+)(?:\s(?:(сброс)|(убить\s(\S+):\s(ид)?(.+))))?)?'
    permission = [ADMIN]

    def main(self, args):
        match = args[0]

        if match[0]:
            q = match[0].replace("\\", "")
            collection = database[q]

            if match[1]:
                collection.drop()
                return "база данных {} сброшена".format(q)

            if match[2]:
                key = match[3].replace("\\", "")
                if match[4]:
                    value = ObjectId(match[5])
                elif match[5].isdigit():
                    value = int(match[5])
                else:
                    value = match[5]
                result = collection.remove({key: value})
                return "из базы данных {} удалено {} записей".format(q, result['n'])

            answer = list(collection.find())
            if not answer:
                return "база данных {} не найдена".format(q)
            return "база данных {}:\n{}".format(q, answer)

        return "список баз данных:\n" + " ".join(database.collection_names())
