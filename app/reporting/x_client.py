from __future__ import annotations

import tweepy


class XClient:
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        access_token: str,
        access_token_secret: str,
    ) -> None:
        auth = tweepy.OAuth1UserHandler(
            consumer_key=api_key,
            consumer_secret=api_secret,
            access_token=access_token,
            access_token_secret=access_token_secret,
        )
        self.client = tweepy.API(auth)

    def verify(self) -> str:
        user = self.client.verify_credentials()
        if user is None:
            raise RuntimeError("X 驗證失敗：無法取得帳號資訊。")
        return getattr(user, "screen_name", "unknown")

    def post_thread(self, tweets: list[str]) -> list[int]:
        ids: list[int] = []
        reply_to: int | None = None
        for t in tweets:
            status = self.client.update_status(status=t, in_reply_to_status_id=reply_to, auto_populate_reply_metadata=True if reply_to else False)
            ids.append(status.id)
            reply_to = status.id
        return ids
