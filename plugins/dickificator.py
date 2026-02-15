from config import *
import api

import re

import dlib
import cv2
import numpy
from PIL import Image, ImageOps

from io import BytesIO

import random
import string

from utils.pluginsystem.types import Defined
from utils.parseid import parse_id


class dickificator(Defined):
    exp = r'(?:хуй|(вейп))(?:\s(.*))?(?:\s|$)'
    name = "хуй"
    description = "хуёфицирует текст или прикреплённое фото"
    cat = 'pics'

    def main(self, args):
        match   = args[0]
        message = args[1]
        chat_id = args[3]

        attaches = message.get("attachments")
        pic_id = parse_id(match[1])

        if not attaches and not pic_id and match[1] and not match[0]:
            query = match[1].lower()
            charset = 'абвгдеёжзийклмнопрстуфхцчшщъыьэюя' + string.punctuation + string.digits + string.whitespace + '«»'
            if any(l not in charset for l in query):
                return 'в твоём запросе есть символы, которые я не могу хуёфицировать'

            def vowel_replace(word):
                mask = re.findall(r'([бвгджзйклмнпрстфхцчшщъь]+)?([аеёиоуыэюя\n])(.*)?', word, re.DOTALL)

                try:
                    fv = mask[0]
                except IndexError:
                    return word

                if fv[1] == '\n':
                    return word
                elif fv[1] in 'ая':
                    return 'хуя' + fv[2]
                elif fv[1] in 'еэ':
                    return 'хуе' + fv[2]
                elif fv[1] in 'ёо':
                    return 'хуё' + fv[2]
                elif fv[1] in 'иы':
                    return 'хуи' + fv[2]
                elif fv[1] in 'ую':
                    return 'хую' + fv[2]

            return ' '.join(list(map(vowel_replace, re.findall(r'\n|\S+', match[1].lower()))))

        elif attaches or pic_id:
            if pic_id:
                with open(pic_id, 'rb') as buff:
                    content = buff.read()
            else:
                photos = list(filter(lambda a: a["type"] == "photo", attaches))

                if len(photos) > 1:
                    return random.choice([
                        "и хули ты мне понакидал",
                        "чё мне делать со всем этим гавном?",
                        "ты одну фотку можешь мне скинуть имбицил ебаный?"
                    ])
                elif not photos:
                    return "не хочу гавно жрать, кинь фотку"

                content = api.save_photo(photos[0]["photo"], from_telegram=message.get('from_telegram'))
                buff = BytesIO(content)
                if api.dangerous_attach(buff, message['user_id'], 'хуёфикатор'):
                    return 'не получилось создать картинку'

            img = numpy.asarray(bytearray(content), dtype="uint8")
            img = cv2.imdecode(img, cv2.IMREAD_COLOR)

            predictor_path = "/root/files/shape_predictor_68_face_landmarks.dat"

            detector = dlib.get_frontal_face_detector()
            predictor = dlib.shape_predictor(predictor_path)

            dets = detector(img)
            if len(dets) == 1:
                face = dets[0]
                shape = predictor(img, face)
                mp = 67  # http://www.pyimagesearch.com/wp-content/uploads/2017/04/facial_landmarks_68markup.jpg
                mouth = shape.part(mp).x, shape.part(mp).y
            elif len(dets) > 1:
                return random.choice([
                    "бля одного выбери, они же толпой меня загасят",
                    "сука мне чё к каждому из них хуй пририсовать по твоему?",
                    "мало мне одно человеческое ебало скидывать, так ты мне их сразу дохуя кидаешь. так и инфаркт схватить можно"
                ])
            else:
                return random.choice([
                    "скинь человека, а не эту поеботу",
                    "чё за хуйню ты мне скинул, ебанат?",
                    "не вижу ни одного человеческого лица здесь"
                ])

            cv2.imwrite(IMAGES_DIR + "dickificator/person.png", img)

            try:
                person = Image.open(IMAGES_DIR + "dickificator/person.png")

                # left_eye = shape.part(37)
                # right_eye = shape.part(43)
                # rotation = degrees(-atan(abs(right_eye.y - left_eye.y) / (right_eye.x - left_eye.x)))
                # print(rotation)
                if match[0]:
                    dick = Image.open(IMAGES_DIR + "dickificator/vape.png")
                else:
                    dick = Image.open(IMAGES_DIR + "dickificator/dick.png")
                dick.thumbnail((face.width(), face.height()), Image.ANTIALIAS)

                left_cheeck = shape.part(4).x
                right_cheeck = shape.part(14).x
                if chat_id != 57:
                    if right_cheeck - mouth[0] > mouth[0] - left_cheeck:
                        dick = ImageOps.mirror(dick)
                        coords = mouth[0] - dick.width, mouth[1]
                    else:
                        coords = mouth
                else:
                    coords = mouth[0] - dick.width // 2, mouth[1]

                person.paste(dick, coords, dick)

            except OSError:
                return 'произошла хуйня при создании картинки'

            person.save(IMAGES_DIR + "upload.jpg")

            upload = api.Upload(api.vk_session)
            photo = upload.photo_messages(IMAGES_DIR + "upload.jpg", message['user_id'], chat_id)[0]

            return '', "photo" + BOT_ID + "_" + str(photo["id"])

        else:
            return random.choice([
                "мда пиздец ты тупой",
                "вот ты чего ждал написав это мой юный аутист"
            ])
