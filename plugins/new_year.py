from config import *
import api

from time import time, localtime, mktime
from datetime import date, timedelta

from PIL import Image, ImageFont, ImageDraw

from utils.pluginsystem.types import Defined


def word_end(n, s1, s2, s3):
    if 5 <= n <= 20:
        return s3
    if n % 10 == 1:
        return s1
    if 2 <= n % 10 <= 4:
        return s2
    return s3


class calc_time(Defined):
    exp = r'сколько(?:\sосталось)?(?:\sдо\sн(?:ового\s)?г(?:ода)?(?:\sу\s(?:(хохлов)))?)\b'
    name = "сколько осталось до нового года"
    description = "скажет сколько осталось до нового года"
    cat = 'pics'
    protect = False

    def get_td(self, user_time):
        return timedelta(seconds=mktime(date(user_time[0] + 1, 1, 1).timetuple()) - mktime(user_time))

    def get_text(self, user_time):
        td = self.get_td(user_time)
        time_left = (td.days * 24 + td.seconds // 3600, td.seconds // 60 % 60, td.seconds % 60)
        return "%s час{}\n%s минут{}\n%s секунд{}".format(
               word_end(time_left[0], '', 'а', 'ов'),
               word_end(time_left[1], 'а', 'ы', ''),
               word_end(time_left[2], 'а', 'ы', '')
        ) % time_left

    def main(self, args):
        match = args[0]

        if match[0]:
            img = Image.open(IMAGES_DIR + "new_year/new_year-uk.jpg")
            image_text = self.get_text(localtime(time() - 3600))
            coords = (315, 142)
            size = 50
        else:
            img = Image.open(IMAGES_DIR + "new_year/new_year.jpg")
            image_text = self.get_text(localtime())
            coords = (315, 142)
            size = 50

        draw = ImageDraw.Draw(img)
        font = ImageFont.truetype("fonts/DroidSans.ttf", size)
        draw.text(coords, image_text, (255, 0, 0), font=font)

        img.save(IMAGES_DIR + "upload.jpg")

        upload = api.Upload(api.vk_session)
        photo = upload.photo_messages(IMAGES_DIR + "upload.jpg", args[2]['id'], args[3], moderate=False)[0]

        return '', "photo" + BOT_ID + "_" + str(photo["id"])
