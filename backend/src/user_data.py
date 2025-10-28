import datetime
import math
from motor.motor_asyncio import AsyncIOMotorClient

def now():
    return math.trunc(datetime.datetime.utcnow().timestamp() * 1000)

class UserData:
    client = None
    db = None
    userCollection = None

    async def connect(self, connection_string, dbname):
        self.client = AsyncIOMotorClient(connection_string)
        self.db = self.client[dbname]
        self.userCollection = self.db["users"]

    async def close(self):
        self.client.close()

    async def findUser(self, name):
        query = { "name": name }
        user = await self.userCollection.find_one(query)
        return user

    async def userExists(self, name):
        user = await self.findUser(name)
        if user is None:
            return False
        return True

    async def createUser(self, name, secret):
        await self.userCollection.insert_one({"name": name, "secret": secret})

    async def setUserVerified(self, name):
        query = { "name": name }
        timestamp_ms = now()
        newvalues = { "$set": {"verified": timestamp_ms, "last_login": timestamp_ms} }
        await self.userCollection.update_one(query, newvalues)

    async def logUserAuthentication(self, name):
        query = { "name": name }
        timestamp_ms = now()
        newvalues = { "$set": {"last_login": timestamp_ms} }
        await self.userCollection.update_one(query, newvalues)

