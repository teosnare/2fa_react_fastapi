import datetime
import math
import uuid
from motor.motor_asyncio import AsyncIOMotorClient

def now():
    return datetime.datetime.utcnow()

class UserData:
    client = None
    db = None
    user_collection = None
    session_collection = None 

    async def connect(self, connection_string: str, dbname: str):
        self.client = AsyncIOMotorClient(connection_string)
        self.db = self.client[dbname]
        self.user_collection = self.db["users"]
        self.session_collection = self.db["sessions"]

        await self.user_collection.create_index("name", unique=True)
        await self.session_collection.create_index("session_id", unique=True)
        await self.session_collection.create_index("expire_at", expireAfterSeconds=0)
        await self.session_collection.create_index("user_id")

    async def close(self):
        self.client.close()

    async def find_user(self, name: str):
        query = { "name": name }
        user = await self.user_collection.find_one(query)
        return user

    async def user_exists(self, name: str):
        user = await self.find_user(name)
        if user is None:
            return False
        return True

    async def create_user(self, name: str, secret: str):
        await self.user_collection.insert_one({"name": name, "secret": secret})

    async def set_user_verified(self, name: str):
        query = { "name": name }
        timestamp = now()
        newvalues = { "$set": {"verified": timestamp, "last_login": timestamp} }
        await self.user_collection.update_one(query, newvalues)

    async def log_user_authentication(self, name: str):
        query = { "name": name }
        timestamp = now()
        newvalues = { "$set": {"last_login": timestamp} }
        await self.user_collection.update_one(query, newvalues)


    async def create_session(self, user_id: str, timeout: int) -> dict:
        timestamp = now()
        expires_at = timestamp + datetime.timedelta(seconds=timeout)
        session_id = uuid.uuid4().hex

        doc = {
            "session_id": session_id,
            "user_id": user_id,
            "created_at": timestamp,
            "expires_at": expires_at
        }
        await self.session_collection.insert_one(doc)
        return doc

    async def delete_session(self, session_id: str):
        await self.session_collection.delete_one({"session_id": session_id})

    async def get_session(self, session_id: str):
        return await self.session_collection.find_one({"session_id": session_id})

    async def get_user_by_id(self, user_id: str):
        return await self.user_collection.find_one({"_id": user_id})

    async def get_valid_session(self, session_id: str):
        session = await self.session_collection.find_one( {"session_id": session_id} )
        if session is None:
            return None
        timestamp = now()
        expires_at = session["expires_at"]
        if expires_at and expires_at < timestamp:
            await self.delete_session(session_id)
            return None
        return session
         
    async def extend_session(self, session_id: str, timeout: int):
        timestamp = now()
        new_expires_at = timestamp + datetime.timedelta(seconds=timeout)
        await self.session_collection.update_one(
            {"session_id": session_id},
            {"$set": {"expires_at": new_expires_at}}
        )
