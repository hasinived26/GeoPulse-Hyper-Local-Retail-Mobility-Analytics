from snowflake_conn import get_connection

conn = get_connection()
cur = conn.cursor()
cur.execute("SELECT CURRENT_USER(), CURRENT_ACCOUNT(), CURRENT_WAREHOUSE()")
print(cur.fetchone())
cur.close()
conn.close()