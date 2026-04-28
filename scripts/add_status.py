import pymysql

try:
    connection = pymysql.connect(host='localhost',
                                 user='root',
                                 password='',
                                 database='database_igreja')
    cursor = connection.cursor()
    cursor.execute("ALTER TABLE catequisandos ADD COLUMN status VARCHAR(50) DEFAULT 'analise'")
    connection.commit()
    print("Sucesso: Coluna 'status' adicionada com sucesso no Banco MySQL!")
except Exception as e:
    print(f"Aviso/Erro: {e}")
finally:
    if 'connection' in locals() and connection.open:
        connection.close()
