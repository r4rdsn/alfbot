from config import *
import api

import dlib
import cv2
import numpy
from PIL import Image, ImageDraw, ImageFilter

import random

from io import BytesIO

from utils.pluginsystem.types import Defined
from utils.parseid import parse_id


class tlen(Defined):
    exp = r'тлен(?:\s(\S+))?(?:$|\s)'
    name = 'тлен'
    description = 'сделает прикреплённое фото безысходным'
    cat = 'pics'

    def main(self, args):
        match   = args[0]
        message = args[1]

        attaches = message.get('attachments')
        pic_id = parse_id(match[0])

        if pic_id:
            with open(pic_id, 'rb') as buff:
                url = buff.read()

        else:
            if attaches is None:
                return 'фотку кинь мне даун бля'

            photos = list(filter(lambda a: a["type"] == "photo", attaches))
            if len(photos) > 1:
                return random.choice([
                    "и хули ты мне понакидал",
                    "чё мне делать со всем этим гавном?",
                    "ты одну фотку можешь мне скинуть имбицил ебаный?"
                ])
            elif not photos:
                return "не хочу гавно жрать, кинь фотку"

            url = api.save_photo(photos[0]["photo"], from_telegram=message.get('from_telegram'))
            buff = BytesIO(url)
            if api.dangerous_attach(buff, message['user_id'], 'тлен'):
                return 'не получилось создать картинку'

        img = numpy.asarray(bytearray(url), dtype="uint8")
        img = cv2.imdecode(img, cv2.IMREAD_COLOR)

        detector = dlib.get_frontal_face_detector()
        dets = detector(img)

        polygons = []
        if dets:
            predictor_path = "/root/files/shape_predictor_68_face_landmarks.dat"
            predictor = dlib.shape_predictor(predictor_path)

            left_eye_landmarks = range(36, 42)
            right_eye_landmarks = range(42, 48)

            for face in dets:
                shape = predictor(img, face)

                polygons.append([(shape.part(l).x, shape.part(l).y) for l in left_eye_landmarks])
                polygons.append([(shape.part(l).x, shape.part(l).y) for l in right_eye_landmarks])

        cv2.imwrite(IMAGES_DIR + "tlen/original.png", img)

        original = Image.open(IMAGES_DIR + "tlen/original.png").convert('LA').convert('RGBA')

        burnt_eyes = Image.new('RGBA', original.size)
        draw = ImageDraw.Draw(burnt_eyes)
        for p_list in polygons:
            draw.polygon(p_list, fill=(255, 255, 255, 255), outline=(255, 255, 255, 255))

        burnt_eyes = burnt_eyes.filter(ImageFilter.GaussianBlur())
        original.paste(burnt_eyes, (0, 0), mask=burnt_eyes)

        overlay = Image.open(IMAGES_DIR + "tlen/template.jpg").convert('RGBA').resize(original.size)

        Image.blend(original, overlay, 0.35).save(IMAGES_DIR + "tlen/result.png")

        upload = api.Upload(api.vk_session)
        photo = upload.photo_messages(IMAGES_DIR + "tlen/result.png", message['user_id'], args[3])[0]

        return '', "photo" + BOT_ID + "_" + str(photo["id"])
