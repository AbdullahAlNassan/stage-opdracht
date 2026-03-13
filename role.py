import sqlite3

# Verbind met de bestaande database
conn = sqlite3.connect("database.db")
cursor = conn.cursor()

# Pas het e-mailadres hieronder aan naar jouw account
email = "abdullah@gmail.com"

cursor.execute(
    "UPDATE users SET role = 'admin' WHERE email = ?",
    (email,),
)

conn.commit()
conn.close()

print("Klaar. Controleer in je app of je nu admin bent.")