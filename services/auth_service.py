from passlib.context import CryptContext

pwd_context=CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)

# Hash the user's password
def hash_password(password:str):
    return pwd_context.hash(password)

# Verify the user's password

def verify_password(plain_password:str,hashed_password:str):
    return pwd_context.verify(plain_password,hashed_password)

