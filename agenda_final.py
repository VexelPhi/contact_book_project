# Importando bibliotecas necessárias para nosso projeto
import time
import os
import unicodedata
import re
import sqlite3

# Definindo a Variável global AGENDA
AGENDA = {}

# Normalização e carregamento/salvamento
def _normalize_str(s):
    if not isinstance(s, str):
        return ''
    s = s.strip()
    s = re.sub(r"\s+", " ", s)
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return s.lower()


def _normalize_phone(p):
    if not isinstance(p, str):
        return ''
    digits = ''.join(ch for ch in p if ch.isdigit())
    return digits


def _normalize_email(e):
    if not isinstance(e, str):
        return ''
    return e.strip().lower()


# Database helpers
def _get_db_path(path='agenda.db'):
    return os.path.abspath(path)


def _ensure_db(path='agenda.db'):
    db_path = _get_db_path(path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS contatos (
            chave TEXT PRIMARY KEY,
            nome TEXT,
            telefone TEXT,
            email TEXT,
            endereco TEXT
        )
    ''')
    conn.commit()
    return conn


# Carrega a agenda do banco de dados (substitui load_csv)
def load_csv(caminho_db='agenda.db'):
    # cria DB e tabela se necessário
    conn = None
    try:
        conn = _ensure_db(caminho_db)
        cur = conn.cursor()
        cur.execute('SELECT chave, nome, telefone, email, endereco FROM contatos')
        rows = cur.fetchall()
        for chave, nome, telefone, email, endereco in rows:
            key = chave or _normalize_str(nome or '')
            info = {
                'nome': nome or (key if key else ''),
                'telefone': telefone,
                'email': email,
                'endereço': endereco  # manter chave antiga com acento para compatibilidade
            }
            AGENDA[key] = info
    except sqlite3.Error as e:
        print('Erro carregando DB:', e)
    finally:
        if conn:
            conn.close()


# Atualiza o banco de dados com o conteúdo da AGENDA (substitui salvar_csv)
def salvar_csv(caminho_db='agenda.db'):
    if not AGENDA:
        print('AGENDA vazia. Nada para salvar.')
        return

    conn = None
    try:
        conn = _ensure_db(caminho_db)
        cur = conn.cursor()

        for key in sorted(AGENDA.keys()):
            info = AGENDA.get(key, {}) or {}
            nome = info.get('nome', key) or ''
            telefone = info.get('telefone') or ''
            email = info.get('email') or ''
            endereco = info.get('endereço') or ''

            # Upsert usando INSERT OR REPLACE
            cur.execute(
                '''INSERT OR REPLACE INTO contatos (chave, nome, telefone, email, endereco)
                   VALUES (?, ?, ?, ?, ?)''',
                (key, nome, telefone, email, endereco)
            )
        conn.commit()
        print(f'Agenda salva no banco de dados: {os.path.abspath(caminho_db)}')
    except sqlite3.Error as e:
        print('Erro ao salvar DB:', e)
    finally:
        if conn:
            conn.close()


# Funções de manipulação usando normalização
def buscar_contato(nome):
    key = _normalize_str(nome)
    if key in AGENDA:
        info = AGENDA[key]
        display = info.get('nome', nome)
        print(f"Nome: {display}")
        for k in sorted(k for k in info.keys() if k != 'nome'):
            val = info.get(k) or ''
            print(f"{k.capitalize()}: {val}")
        print("--------------------------------")
    else:
        print("Contato não está disponível na sua agenda")


def mostrar_todo_contatos():
    if not AGENDA:
        print('AGENDA vazia')
        return
    for key in sorted(AGENDA.keys()):
        info = AGENDA[key]
        buscar_contato(info.get('nome', key))


def incluir_editar_contato(nome, telefone, email, endereco):
    if not nome:
        print('Nome vazio. Operação cancelada.')
        return
    key = _normalize_str(nome)
    info = {
        'telefone': _normalize_phone(telefone),
        'email': _normalize_email(email),
        'endereço': endereco.strip() if isinstance(endereco, str) else '',
        'nome': nome.strip()
    }
    AGENDA[key] = info
    print(f"Contato {info['nome']} incluído/atualizado com sucesso!")


def excluir_contato(nome):
    key = _normalize_str(nome)
    if key in AGENDA:
        info = AGENDA.pop(key)
        # remover do DB também
        conn = None
        try:
            conn = _ensure_db()
            cur = conn.cursor()
            cur.execute('DELETE FROM contatos WHERE chave = ?', (key,))
            conn.commit()
        except sqlite3.Error as e:
            print('Erro ao excluir do DB:', e)
        finally:
            if conn:
                conn.close()

        print(f"Contato {info.get('nome', nome)} excluído com sucesso!")
    else:
        print('Contato não encontrado.')


# Interface de Usuário
def interface_usuario():
    while True:
        print("\n--- AGENDA ---")
        print("1. Buscar contato")
        print("2. Mostrar todos os contatos")
        print("3. Incluir/Editar contato")
        print("4. Excluir contato")
        print("5. Salvar agenda")
        print("6. Sair")
        opc = input("Escolha uma opção (1-6): ").strip()

        if opc == '1':
            nome = input("Nome do contato: ").strip()
            if nome:
                buscar_contato(nome)
            else:
                print("Nome vazio. Operação cancelada.")

        elif opc == '2':
            mostrar_todo_contatos()

        elif opc == '3':
            nome = input("Nome: ").strip()
            if nome in AGENDA:
                telefone = input("Novo Telefone: ").strip()
                email = input("Novo Email: ").strip()
                endereco = input("Novo Endereço: ").strip()
            else:
                print('Contato Inexistente. Incluindo novo contato!')
                telefone = input("Telefone: ").strip()
                email = input("Email: ").strip()
                endereco = input("Endereço: ").strip()
            if nome:
                incluir_editar_contato(nome, telefone, email, endereco)
            else:
                print("Nome vazio. Operação cancelada.")

        elif opc == '4':
            nome = input("Nome do contato a excluir: ").strip()
            excluir_contato(nome)

        elif opc == '5':
            print('Salvando a agenda no banco de dados...')
            time.sleep(1)
            salvar_csv()
            print('Banco atualizado com sucesso!')

        elif opc == '6':
            print("Saindo....")
            time.sleep(1)
            break

        else:
            print("Opção inválida. Tente novamente.")


# Execução
if __name__ == "__main__":
    load_csv()
    interface_usuario()
