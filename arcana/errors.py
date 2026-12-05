"""Exceptions whose message can be shown to the user."""


class ScryfallUnavailable(Exception):
    """Scryfall didn't answer, or refused the request."""


class DeckError(Exception):
    """A problem with the deck that can be shown to the user."""

    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status
