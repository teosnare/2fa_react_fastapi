from tinydb import TinyDB, where
import datetime

# Load users from file if it exists SECURITY RISK: this is not secure, we should use a database or a more secure storage !!! 

class UserData:
    db = None
    userTable = None

    def __init__(self, dbpath):
        self.db = TinyDB(dbpath, sort_keys=True, indent=2)
        self.userTable = self.db.table("users")

    def findUser(self, name):
        users = self.userTable.search(where("name") == name)
        if len(users) > 0:
            return users[0]
        return None

    def userExists(self, name):
        users = self.userTable.search(where("name") == name)
        if len(users) > 0:
            return True
        return False

    def createUser(self, name, secret):
        self.userTable.insert({'name': name, 'secret': secret})

    def setUserVerified(self, name):
        self.userTable.update({'verified': datetime.datetime.utcnow().timestamp()}, where("name") == name)
