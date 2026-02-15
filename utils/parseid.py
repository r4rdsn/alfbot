from api import vk
import os.path
import re


def parse_link(data):
    link = re.match(r"(?:(?:https?://)?(?:vk.com)?/(\S+))|(?:\[(\S+)\|.*\])", data)
    return (link.group(1) if link.group(1) else link.group(2)) if link else data


def user(data, **kwargs):
    try:
        user = vk.users.get(user_ids=int(data) if data.isdigit() else parse_link(data), **kwargs)[0]
        return user if kwargs.get('fields') else user['id']
    except:
        return


def public(data):
    try:
        return vk.groups.getById(group_id=int(data) if data.isdigit() else parse_link(data))[0]["id"]
    except:
        return


def unknown(data):
    try:
        response = vk.utils.resolveScreenName(screen_name=parse_link(data))
        return -response['object_id'] if response['type'] == 'group' else response['object_id']
    except:
        return


def parse_id(data):
    if data:
        alias = re.match(r'(?:(?:https?://)?alfbot.xyz/pics/)?([a-f0-9]+)', data)
        if alias:
            pic_path = '/var/www/web/pics/{}.png'.format(alias.group(1))
            return pic_path if os.path.isfile(pic_path) else None
