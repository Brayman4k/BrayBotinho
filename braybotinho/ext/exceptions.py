# -*- coding: utf-8 -*-
from twitchio.ext.commands import (
    ArgumentError,
    BadArgument,
    CommandError,
    CommandInvokeError,
    CommandNotFound,
    CommandOnCooldown,
    ConversionError,
    GuardFailure,
    MissingRequiredArgument,
)

# Nomes antigos (TwitchIO 2) mantidos para compatibilidade
CheckFailure = GuardFailure
InvalidArgument = (ArgumentError, BadArgument, ConversionError, MissingRequiredArgument)

__all__ = (
    "BadArgument",
    "CheckFailure",
    "CommandError",
    "CommandInvokeError",
    "CommandNotFound",
    "CommandOnCooldown",
    "GuardFailure",
    "InvalidArgument",
    "MissingRequiredArgument",
)
