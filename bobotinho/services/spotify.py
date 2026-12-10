# -*- coding: utf-8 -*-
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials

__all__ = ("Spotify",)


class Spotify:
    def __init__(self, *, client: str, secret: str) -> None:
        self.client = client
        self.secret = secret
        self._api = None

    @property
    def api(self) -> spotipy.Spotify:
        # Criado só quando usado: versões novas do spotipy falham na hora se não houver chave,
        # o que impedia o cog de jogos de carregar sem credenciais do Spotify.
        if self._api is None:
            credentials = SpotifyClientCredentials(client_id=self.client, client_secret=self.secret)
            self._api = spotipy.Spotify(client_credentials_manager=credentials)
        return self._api

    async def close(self) -> None:
        pass

    def get_songs_from_playlist(self, *, url: str) -> list[dict]:
        playlist = self.api.playlist(url)
        if playlist:
            return [
                {
                    "track_name": track["track"]["name"],
                    "artist_name": track["track"]["artists"][0]["name"],
                    "track_url": track["track"]["external_urls"]["spotify"],
                }
                for track in playlist["tracks"]["items"]
            ]
