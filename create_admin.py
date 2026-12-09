import sqlite3
from getpass import getpass
import bcrypt

from database import get_connection, init_db


def main():
    init_db()
    username = input("Usuário admin: ").strip().lower()
    password = getpass("Senha admin (min 6 caracteres): ")
    confirm = getpass("Confirme a senha: ")

    if len(username) < 3 or len(password) < 6:
        print("Erro: usuário deve ter pelo menos 3 caracteres e senha pelo menos 6.")
        return

    if password != confirm:
        print("Erro: as senhas não conferem.")
        return

    pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    try:
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
                (username, pw_hash),
            )
        print(f"Admin '{username}' criado com sucesso.")
    except sqlite3.IntegrityError:
        with get_connection() as conn:
            conn.execute(
                "UPDATE admins SET password_hash = ? WHERE username = ?",
                (pw_hash, username),
            )
        print(f"Admin '{username}' já existia; senha atualizada com sucesso.")


if __name__ == "__main__":
    main()