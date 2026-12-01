import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

from .models import GameRoom
from .permissions import can_access_room


class GameConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_code = self.scope["url_route"]["kwargs"]["room_code"].upper()
        self.group_name = f"game_{self.room_code}"
        user = self.scope.get("user")

        allowed = await self._is_authorized(user, self.room_code)
        if not allowed:
            await self.close(code=4003)
            return

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        if text_data is None:
            await self.close(code=1003)
            return
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            await self.close(code=1003)
            return

        if not isinstance(data, dict):
            await self.close(code=1003)
            return

        if data.get("type") == "ping":
            await self.send(text_data=json.dumps({"type": "pong"}))
            return

        await self.close(code=1008)

    async def game_event(self, event):
        await self.send(text_data=json.dumps(event["data"]))

    @database_sync_to_async
    def _is_authorized(self, user, room_code: str) -> bool:
        room = GameRoom.objects.filter(room_code=room_code).first()
        return room is not None and can_access_room(user, room)
