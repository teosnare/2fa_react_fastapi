import pymongo
import datetime


class UserData:
    client = None
    db = None
    userCollection = None

    def __init__(self, connection_string, dbname):
        self.client = pymongo.MongoClient(connection_string)
        self.db = self.client[dbname]
        self.userCollection = self.db["users"]

    def findUser(self, name):
        query = { "name": name }
        user = self.userCollection.find_one(query)
        return user

    def userExists(self, name):
        user = self.findUser(name)
        if user is None:
            return False
        return True

    def createUser(self, name, secret):
        self.userCollection.insert_one({'name': name, 'secret': secret})

    def setUserVerified(self, name):
        query = { "name": name }
        newvalues = { "$set": {'verified': datetime.datetime.utcnow().timestamp()} }
        self.userCollection.update_one(query, newvalues)
