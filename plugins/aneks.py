from config import *
import api

import requests
import random
import re

from bs4 import BeautifulSoup
from PIL import Image, ImageFont, ImageDraw

from utils.pluginsystem.types import Defined


class anek(Defined):
    exp = r'(?:анек|стояп|ржум[еэ]н)(?:\s(.+))?(?:$|\s)'
    name = "анек"
    description = "ржумен даст рандомный стояп"
    cat = 'random'
    protect = False

    def main(self, args):
        match = args[0]

        if match[0]:
            anek = re.findall(r"[А-ЯЁа-яё0-9a-zA-Z]+[.!?]?", match[0])
            if len(anek) < 4:
                return 'в анеке должно быть как минимум 4 слова'

        else:
            try:
                anekdot_content = requests.get("https://www.anekdot.ru/rss/yandex_rnd_rss.xml").content
            except requests.exceptions.ConnectionError:
                answer = "ржумен передаёт что он вспомнил очень смешной анек нашёл но там %s, так что попробуй ещё раз" % random.choice([
                    "мат",
                    "про секс",
                    "про путина",
                    "про хохлов"
                ])
                return answer

            soup = BeautifulSoup(anekdot_content, "xml")
            anek = re.findall(r"[А-ЯЁа-яё0-9]+[.!?]?", soup.findAll("description")[random.randint(2, 31)].string)

        image_text = []
        step = len(anek) / 4
        last = 0.0

        while last < len(anek):
            image_text.append(anek[int(last):int(last + step)])
            last += step

        img = Image.open(IMAGES_DIR + "rjuman/%d.jpg" % random.randint(0, 4))
        draw = ImageDraw.Draw(img)

        text_coord = ((5, 10), (255, 10), (5, 324), (255, 324))

        for i, text_words in enumerate(image_text):
            # text_layer = Image.new('RGBA', img.size)
            # draw = ImageDraw.Draw(text_layer)
            text = " ".join(text_words)

            sep = len(text) // 30
            if sep % 2 == 0:
                text_words.insert(round(len(text_words) / 2), '\n')
                text = " ".join(text_words)

            fontsize = 40
            font_dir = "fonts/lobster.ttf"

            font = ImageFont.truetype(font_dir, fontsize)
            textsize = draw.textsize(text, font)
            while textsize[0] > img.size[0] // 2 - 5 * 2:
                fontsize -= 1
                font = ImageFont.truetype(font_dir, fontsize)
                textsize = draw.textsize(text, font)

            dc = text_coord[i]
            coord = (dc[0] + random.randint(0, 245 - textsize[0]), dc[1] + random.randint(0, 304 - textsize[1]))
            draw.text((coord[0] - 2, coord[1]), " " + text, (0, 0, 0), font=font)
            draw.text(coord, " " + text, (255, 255, 255), font=font)
            # text_layer = text_layer.rotate(random.uniform(-22.5, 22.5))
            # img.paste(text_layer, (0, 0), text_layer)

        img.save(IMAGES_DIR + "upload.jpg")

        upload = api.Upload(api.vk_session)
        photo = upload.photo_messages(IMAGES_DIR + "upload.jpg", args[2]['id'], args[3], moderate=False)[0]

        return "", "photo" + BOT_ID + "_" + str(photo["id"])
