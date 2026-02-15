import logging


class c:
    d = '\033[0;30m'
    bg = '\033[1;30m'
    r = '\033[0;31m'
    br = '\033[1;31m'
    l = '\033[0;32m'
    bl = '\033[1;32m'
    o = '\033[0;33m'
    y = '\033[1;33m'
    b = '\033[0;34m'
    bb = '\033[1;34m'
    p = '\033[0;35m'
    bp = '\033[1;35m'
    c = '\033[0;36m'
    bc = '\033[1;36m'
    g = '\033[0;37m'
    w = '\033[1;37m'
    e = '\033[0m'


def configure_logger():
    logger = logging.getLogger("bot")
    logger.setLevel(logging.INFO)
    terminal_logger = logging.StreamHandler()
    formatter = logging.Formatter(f"\r{c.g}[%(asctime)s.%(msecs).03d]{c.e} %(message)s", datefmt="%H:%M:%S")
    terminal_logger.setFormatter(formatter)
    logger.addHandler(terminal_logger)
    logger.propagate = False
    return logger


logger = configure_logger()


def log_message(direction, id, peer_id, message, attaches, add=None):
    d = f'{c.bc}-> ' if direction == 'out' else (f'{c.bl}<- ' if direction == 'in' else '')
    chat = peer_id - 2_000_000_000 if peer_id > 2_000_000_000 else " лс "
    msg = repr(message)[1:-1]
    v = f'{c.y}[{add}]{c.e} ' if add else ''
    a = ((" " if message else '') + "(%s)" % attaches) if attaches and not add else ""

    logger.info(f'{d}{c.g}<{c.e}{id:<9}{c.g}>|{c.e}{chat:<4}{c.g}|{c.e} {v}{msg}{c.g}{a}{c.e}')


def log_outcoming_message(message, sent, attaches=None):
    log_message('out', message['user_id'], message['peer_id'], sent, attaches)


def log_incoming_message(message, add=None):
    log_message('in', message['user_id'], message['peer_id'], message['body'], ", ".join(a["type"] for a in message["attachments"]) if message.get('attachments') else None, add=add)

