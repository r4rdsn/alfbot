from config import *
import api

import os
from PIL import Image

from utils.pluginsystem.types import Defined
from utils.parseid import parse_id


class distort(Defined):
    exp = r'дисторт(?:\s(\d\d?|100))?(?:\s(\S+))?(?:\s|$)'
    name = 'дисторт'
    description = "разъебать фото как ретард"
    cat = 'pics'

    def main(self, args):
        match = args[0]
        message = args[1]

        attaches = message.get('attachments')
        pic_id = parse_id(match[1])

        if pic_id:
            directory = pic_id

        else:
            if attaches is not None:
                photos = list(filter(lambda a: a["type"] == "photo", attaches))

            if attaches is None or not photos:
                return 'фотку кинь мне даун бля'

            directory = api.save_photo(photos[0]["photo"], IMAGES_DIR + 'distort/victim.jpg', from_telegram=message.get('from_telegram'))
        with Image.open(directory) as victim:
            size = victim.size

        output = IMAGES_DIR + 'distort/output.png'
        os.system("convert {} -liquid-rescale '{}%' {}".format(directory, (100 - int(match[0])) if match[0] else 50, output))
        photo_out_dir = IMAGES_DIR + 'distort/result.png'

        with Image.open(output) as img:
            img.convert('RGBA').resize(size, Image.ANTIALIAS).save(photo_out_dir)

        upload = api.Upload(api.vk_session)
        photo = upload.photo_messages(photo_out_dir, message['user_id'], args[3])[0]

        return '', 'photo{}_{}'.format(BOT_ID, photo['id'])
