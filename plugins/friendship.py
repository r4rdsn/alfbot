from config import *
import api

import requests
from PIL import Image, ImageFont, ImageDraw

from utils import parseid
from utils.pluginsystem.types import Defined


class friendship(Defined):
    exp = r'дружба\s(\S+)\s(\S+)\b'
    name = "дружба"
    description = "сделает мем про дружбу из двух страниц в вк"

    def main(self, args):
        match   = args[0]
        message = args[1]

        directory = IMAGES_DIR + 'friendship/friend.jpg'

        pfriend = parseid.user(match[0], fields=' ', lang='en')
        if pfriend is not None:
            nfriend = parseid.user(match[1], fields='photo_400_orig,photo_200_orig', lang='en') if match[0] else None

        if pfriend is None or nfriend is None:
            return "узер не найден. не выёбывайся и введи нормальную ссылку."

        if 'photo_400_orig' in nfriend:
            nfriend_photo_url = nfriend['photo_400_orig']
        elif 'photo_200_orig' in nfriend:
            nfriend_photo_url = nfriend['photo_200_orig']
        else:
            return 'я не могу получить аву со страницы нового друга. скорее всего это связано с тем, что его страница заблокирована. а это значит, что ты тупой мудак и не смог мне скинуть страницу на нормального человека.'

        pfriend_photos = [p['photo_604'] for p in api.vk.photos.get(owner_id=pfriend['id'], album_id='profile', rev=True, count=2)['items'] if 'photo_604' in p]

        if len(pfriend_photos) < 2:
            return 'я не могу получить фотки со страницы старого друга. скорее всего это связано с тем, что у него на странице меньше двух аватарок.'

        nfriend_url = requests.get(nfriend_photo_url)
        with open(directory, 'wb') as f:
            f.write(nfriend_url.content)
        if api.dangerous_attach(directory, nfriend['id'], 'дружбу'):
            return 'на странице нового друга находится небезопасный контент'

        for i, pfriend_photo_url in enumerate(pfriend_photos):
            pfriend_url = requests.get(pfriend_photo_url)
            tempdir = f'{IMAGES_DIR}friendship/pfriend{i+1}.jpg'
            with open(tempdir, 'wb') as f:
                f.write(pfriend_url.content)
            if api.dangerous_attach(tempdir, pfriend['id'], 'дружбу'):
                return 'на странице старого друга находится небезопасный контент'

        img = Image.open(directory).convert('RGBA')
        text_layer = Image.new('1', img.size)
        draw = ImageDraw.Draw(text_layer)

        text = 'Friendship ended with {}'.format(pfriend['first_name'].upper())
        font_dir, fontsize = "fonts/ARIALNB.ttf", 11

        font = new_font = ImageFont.truetype(font_dir, fontsize)
        head_textsize = new_textsize = draw.textsize(text, new_font)
        while new_textsize[0] < img.size[0] - 20:
            font = new_font
            head_textsize = new_textsize
            fontsize += 1
            new_font = ImageFont.truetype(font_dir, fontsize)
            new_textsize = draw.textsize(text, new_font)
        draw.text((5, 0), text, font=font, fill='#ffffff')

        text = 'Now\n{}\nis my\nbest friend'.format(nfriend['first_name'].upper())
        font = ImageFont.truetype(font_dir, fontsize - 10)
        textsize = draw.textsize(text, font)
        draw.text((img.size[0] // 2 - textsize[0] // 2, head_textsize[1]), text, font=font, fill='#ffffff')

        text_layer = text_layer.resize((text_layer.size[0], int(text_layer.size[1] * 2)))
        gradient = Image.open(IMAGES_DIR + 'friendship/gradient.png').resize((head_textsize[0] + 5, (textsize[1] + head_textsize[1]) * 2)).convert('RGBA')

        mask = Image.new('1', gradient.size)
        mask.paste(text_layer, (0, 0), text_layer)

        img.paste(gradient, (5, 0), mask)

        pfriend1 = Image.open(IMAGES_DIR + 'friendship/pfriend1.jpg').resize((img.size[0] // 4, img.size[1] // 2)).convert('RGBA')
        pfriend2 = Image.open(IMAGES_DIR + 'friendship/pfriend2.jpg').resize((img.size[0] // 4, img.size[1] // 2)).convert('RGBA')

        img.paste(pfriend1, (0, img.size[1] - pfriend1.size[1]), pfriend1)
        img.paste(pfriend2, (img.size[0] - pfriend2.size[0], img.size[1] - pfriend1.size[1]), pfriend2)

        draw = ImageDraw.Draw(img)
        draw.line((0, img.size[1] // 2, pfriend1.size[0], img.size[1]), fill='#00ff00', width=3)
        draw.line((pfriend1.size[0], img.size[1] // 2, 0, img.size[1]), fill='#00ff00', width=3)
        draw.line((img.size[0] - pfriend2.size[0], img.size[1] // 2, img.size[0], img.size[1]), fill='#00ff00', width=3)
        draw.line((img.size[0], img.size[1] // 2, img.size[0] - pfriend2.size[0], img.size[1]), fill='#00ff00', width=3)

        img.save(IMAGES_DIR + "friendship/result.png")

        upload = api.Upload(api.vk_session)
        photo = upload.photo_messages(IMAGES_DIR + "friendship/result.png", message['user_id'], args[3])[0]

        return '', "photo" + BOT_ID + "_" + str(photo["id"])
