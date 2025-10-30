import bcrypt

def hashpw(plain):
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()

admin_pw = hashpw("AdminPass123!")    # you can change these passwords
user_pw  = hashpw("UserPass123!")

print("INSERT INTO users (username, password_hash, role, full_name, email) VALUES ('admin1', '{}', 'admin', 'Admin One', 'admin1@example.com');".format(admin_pw))
print("INSERT INTO users (username, password_hash, role, full_name, email) VALUES ('employee1', '{}', 'employee', 'Employee One', 'emp1@example.com');".format(user_pw))
