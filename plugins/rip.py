from config import *
import api

import random
import requests
from datetime import datetime
from PIL import Image, ImageFont, ImageDraw, ImageFilter

from utils import parseid
from utils.pluginsystem.types import Defined


class put_text(Defined):
    exp = r'текст\s(чб\s)?(?:\s(\S+))?(.+)(?:\s|$)'
    name = "текст"
    description = "наложит на прикреплённую фотографию текст модным шрифтом"
    cat = 'pics'

    def main(self, args):
        match   = args[0]
        message = args[1]

        if 'vbif' in match[2] or 'вбиф' in match[2]:
            return 'отсоси тупой школьник'

        attaches = message.get('attachments')
        pic_id = parseid.parse_id(match[1])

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

            directory = api.save_photo(photos[0]["photo"], IMAGES_DIR + 'victim.jpg', from_telegram=message.get('from_telegram'))

        if api.dangerous_attach(directory, message['user_id'], 'текст', directory):
            return 'не получилось создать картинку'

        img = Image.open(directory)
        if match[0]:
            img = img.convert('LA').convert('RGB')
        else:
            img = img.convert('RGB')
        width, height = img.size

        text_layer = Image.new('RGBA', img.size)
        shadow = ImageDraw.Draw(text_layer)

        font_dir, fontsize = "/root/alfbot/fonts/lobster.ttf", 35
        text = match[2].replace('\\', '')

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
        new_coords = ((width // 2) - (new_textsize[0] // 2), height - new_textsize[1] - 15)
        draw.text(new_coords, text, (255, 255, 255), font=new_font)
        img.paste(text_layer, (0, 0), mask=text_layer)

        img.save(IMAGES_DIR + "requiem.png")

        upload = api.Upload(api.vk_session)
        photo = upload.photo_messages(IMAGES_DIR + "requiem.png", message['user_id'], args[3])[0]

        return '', "photo" + BOT_ID + "_" + str(photo["id"])


class rest_in_peace(Defined):
    exp = (r'рип'
           r'(?:\s((?:[1-9]\d?\.){2}\d{4}-(?:[1-9]\d?\.){2}\d{4}))?'
           r'(?:\s((\S+)(?:\s(.+))?))?(?:\s|$)')
    name = "рип"
    description = "присобачит прикрепленную фотографию на надгробие"

    def main(self, args):
        match   = args[0]
        message = args[1]

        directory = IMAGES_DIR + 'grave/victim.jpg'

        attaches = message.get('attachments')

        if attaches is None:
            if not match[3]:
                return 'нужно ввести эпитафию'

            text = match[3]
            pic_id = parseid.parse_id(match[2])
            if pic_id:
                directory = pic_id
            else:
                victim = (parseid.user(match[2], fields='photo_400_orig,photo_200_orig,bdate') if match[2] else None)
                if victim is None:
                    return "узер не найден. не выёбывайся и введи нормальную ссылку или кинь фото с накладываемым текстом."

                text = match[3]

                if 'photo_400_orig' in victim:
                    photo_url = victim['photo_400_orig']
                elif 'photo_200_orig' in victim:
                    photo_url = victim['photo_200_orig']
                else:
                    return 'я не могу получить аву со страницы пидара, которого ты мне закинул. скорее всего это связано с тем, что его страница заблокирована. а это значит, что ты тупой мудак и не мог мне скинуть страницу на нормального человека.'

                victim_url = requests.get(photo_url)
                with open(directory, 'wb') as f:
                    f.write(victim_url.content)

                if api.dangerous_attach(directory, message['user_id'], 'рип', directory):
                    return 'не получилось создать картинку'

            if not match[0]:
                bdate = victim.get('bdate')
                if bdate is None:
                    dates = '??.??.????'
                elif len(bdate.split('.')) < 3:
                    dates = bdate + '.????'
                else:
                    dates = bdate

                dates += datetime.now().strftime("-%-d.%-m.%Y")

            else:
                dates = match[0]

        else:
            if not match[1]:
                return 'нужно ввести эпитафию'

            text = match[1]
            photos = list(filter(lambda a: a["type"] == "photo", attaches))
            if len(photos) > 1:
                return random.choice([
                    "и хули ты мне понакидал",
                    "чё мне делать со всем этим гавном?",
                    "ты одну фотку можешь мне скинуть имбицил ебаный?"
                ])
            elif not photos:
                return "не хочу гавно жрать, кинь фотку"

            dates = (match[0] if match[0] else '??.??.????' + datetime.now().strftime("-%-d.%-m.%Y"))
            api.save_photo(photos[0]["photo"], directory, from_telegram=message.get('from_telegram'))

        img = Image.open(directory).convert('LA').convert('RGBA')
        img.thumbnail((350, 175), Image.ANTIALIAS)

        stripe = Image.open(IMAGES_DIR + "black_stripe.png").convert('RGBA')
        stripe.thumbnail((img.width // 4, img.height // 4), Image.ANTIALIAS)
        img.paste(stripe, (img.width - stripe.width, img.height - stripe.height), stripe)

        stone = Image.open(IMAGES_DIR + 'grave/stonewide.png').convert('RGBA')
        pic_coords = (stone.width // 2 - img.width // 2, 162 - img.height // 2)
        stone.paste(img, pic_coords, img)

        font_dir, fontsize = "/root/alfbot/fonts/lobster.ttf", 18
        dates_font = ImageFont.truetype(font_dir, fontsize)
        draw = ImageDraw.Draw(stone)
        dates_size = draw.textsize(dates, dates_font)
        victim_bottom = pic_coords[1] + img.height
        draw.text((stone.width // 2 - dates_size[0] // 2, victim_bottom), dates, (0, 0, 0), font=dates_font)

        text = text.replace('\\', '')
        text_fontsize = 1

        font = new_font = ImageFont.truetype(font_dir, text_fontsize)
        textsize = new_textsize = draw.textsize(text, new_font)
        bottom_rect_split = victim_bottom + dates_size[1]
        while bottom_rect_split + new_textsize[1] < 310 and new_textsize[0] < 430:
            font = new_font
            textsize = new_textsize
            fontsize += 1
            new_font = ImageFont.truetype(font_dir, fontsize)
            new_textsize = draw.textsize(text, new_font)

        draw.text((stone.width // 2 - textsize[0] // 2, bottom_rect_split), text, (0, 0, 0), font=font)

        stone.save(IMAGES_DIR + "grave/result.png")

        upload = api.Upload(api.vk_session)
        photo = upload.photo_messages(IMAGES_DIR + "grave/result.png", message['user_id'], args[3])[0]

        return '', "photo" + BOT_ID + "_" + str(photo["id"])
