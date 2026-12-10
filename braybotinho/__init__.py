# -*- coding: utf-8 -*-
from braybotinho.ext.config import config
from braybotinho.ext.logger import logger
from braybotinho.services.bugsnag import bugsnag_handler

__title__ = "braybotinho"
__author__ = "Leandro César"
__license__ = "GNU"
__copyright__ = "Copyright 2020 bobotinho (original), 2026 braybotinho"
__version__ = config.version

__all__ = ("config", "logger")

try:
    # sem chave, o Bugsnag não é ligado: ligado com chave vazia, ele tentava enviar cada erro (e falhava ao desligar)
    if not config.bugsnag_key:
        raise KeyError("BUGSNAG_KEY não configurada: erros só vão para o log")
    handler = bugsnag_handler(key=config.bugsnag_key, version=config.version, stage=config.stage)
except Exception as error:
    logger.info(error)
else:
    logger.addHandler(handler)
