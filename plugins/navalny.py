from config import *
import api

from PIL import Image

from utils.pluginsystem.types import Defined
from utils.parseid import parse_id


class navalny(Defined):
    exp = r'(?:навальный|нэвэльный)(?:\s(\S+))?\b'
    name = 'навальный'
    description = "подготовит прикрепленную фотографию к выборам президента"
    cat = 'pics'

    def main(self, args):
        match = args[0]
        message = args[1]

        attaches = message.get('attachments')
        pic_id = parse_id(match[0])

        if pic_id:
            directory = pic_id

        else:
            if attaches is not None:
                photos = list(filter(lambda a: a["type"] == "photo", attaches))

            if attaches is None or not photos:
                return 'фотку кинь мне даун бля'

            directory = api.save_photo(photos[0]["photo"], IMAGES_DIR + 'navalny/victim.jpg', from_telegram=message.get('from_telegram'))

        if api.dangerous_attach(directory, message['user_id'], 'навального', directory):
            return 'не получилось создать картинку'

        img = Image.open(directory).convert('RGBA')

        exclamation = Image.open(IMAGES_DIR + 'navalny/navalny.png').convert('RGBA')
        ratio = img.height / exclamation.height
        exclamation = exclamation.resize((int(exclamation.width * ratio), int(exclamation.height * ratio)), Image.ANTIALIAS)

        foreground = Image.new('RGBA', img.size, "white")
        foreground.paste(exclamation, (img.size[0] // 2 - exclamation.size[0] // 2, 0), exclamation)

        photo_out_dir = IMAGES_DIR + 'navalny/result.png'
        Image.blend(img, foreground, 0.35).save(photo_out_dir)

        upload = api.Upload(api.vk_session)
        photo = upload.photo_messages(photo_out_dir, message['user_id'], args[3])[0]

        return '', 'photo{}_{}'.format(BOT_ID, photo['id'])
