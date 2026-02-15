from config import *
import api

import random
from io import BytesIO
from PIL import Image, ImageFont, ImageDraw, ImageFilter

from utils.pluginsystem.types import Defined
from utils.parseid import parse_id


class bletb(Defined):
    exp = r'шакал(?:\s(\d))?(?:\s(?:(\S+)|(.+)))?(?:\s|$)'
    name = "шакал"
    description = "сожмет фотографию"
    cat = 'pics'

    def main(self, args):
        match   = args[0]
        message = args[1]

        attaches = message.get('attachments')
        pic_id = parse_id(match[1])

        if pic_id:
            directory = pic_id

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

            directory = api.save_photo(photos[0]['photo'], IMAGES_DIR + 'bledb.jpg', from_telegram=message.get('from_telegram'))

            if api.dangerous_attach(IMAGES_DIR + 'bledb.jpg', message['user_id'], 'шакал', IMAGES_DIR + 'bledb.jpg'):
                return 'не получилось создать картинку'

        img = Image.open(directory).convert('RGB')
        width, height = img.size

        buffout = BytesIO()

        img.save(buffout, "JPEG", quality=(10 - int(match[0]) if match[0] else 3), optimize=False)
        buffout.seek(0)
        img = Image.open(BytesIO(buffout.read()))

        if match[2]:
            text_layer = Image.new('RGBA', img.size)
            shadow = ImageDraw.Draw(text_layer)

            font_dir, fontsize = "/root/alfbot/fonts/lobster.ttf", 35
            text = match[2]

            font = new_font = ImageFont.truetype(font_dir, fontsize)
            textsize = new_textsize = shadow.textsize(text, new_font)
            while new_textsize[0] > width and fontsize > 1:
                font = new_font
                textsize = new_textsize
                fontsize -= 1
                new_font = ImageFont.truetype(font_dir, fontsize)
                new_textsize = shadow.textsize(text, new_font)

            coords = ((width // 2) - (textsize[0] // 2), height - textsize[1] - 15)
            shadow.text(coords, text, (0, 0, 0), font=font)
            text_layer = text_layer.filter(ImageFilter.GaussianBlur())
            draw = ImageDraw.Draw(text_layer)
            draw.text(coords, text, (255, 255, 255), font=new_font)
            img.paste(text_layer, (0, 0), mask=text_layer)

        img.save(IMAGES_DIR + "shakal.jpg")
        buffout.close()

        upload = api.Upload(api.vk_session)
        photo = upload.photo_messages(IMAGES_DIR + "shakal.jpg", message['user_id'], args[3])[0]

        return '', "photo" + BOT_ID + "_" + str(photo["id"])
