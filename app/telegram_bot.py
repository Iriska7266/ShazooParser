from telegram import Bot


class TelegramSender:
    def __init__(self, token: str, chat_id: str) -> None:
        self._bot = Bot(token=token)
        self._chat_id = chat_id

    async def start(self) -> None:
        await self._bot.initialize()

    async def stop(self) -> None:
        await self._bot.shutdown()

    async def send_messages(self, messages: list[str]) -> None:
        for message in messages:
            await self._bot.send_message(chat_id=self._chat_id, text=message)
