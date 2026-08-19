import os
import time
import argparse
import psycopg2

SYNC_INTERVAL = int(os.environ.get("SYNC_INTERVAL_SECONDS", "10"))

DB1_CONFIG = {
    "host": os.environ["DB1_HOST"],
    "port": os.environ["DB1_PORT"],
    "dbname": os.environ["DB1_NAME"],
    "user": os.environ["DB1_USER"],
    "password": os.environ["DB1_PASSWORD"],
}

DB2_CONFIG = {
    "host": os.environ["DB2_HOST"],
    "port": os.environ["DB2_PORT"],
    "dbname": os.environ["DB2_NAME"],
    "user": os.environ["DB2_USER"],
    "password": os.environ["DB2_PASSWORD"],
}


def wait_for_db(config, label):
    while True:
        try:
            conn = psycopg2.connect(**config)
            conn.close()
            print(f"[{label}] 연결 성공")
            return
        except Exception:
            print(f"[{label}] 아직 준비 안 됨, 2초 후 재시도...")
            time.sleep(2)


def ensure_target_table(conn):
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                created_at TIMESTAMP
            );
        """)
    conn.commit()


def sync_once():
    src = psycopg2.connect(**DB1_CONFIG)
    dst = psycopg2.connect(**DB2_CONFIG)
    try:
        ensure_target_table(dst)

        # db2에 이미 옮겨진 것 중 가장 큰 id 확인
        with dst.cursor() as cur:
            cur.execute("SELECT COALESCE(MAX(id), 0) FROM items;")
            last_synced_id = cur.fetchone()[0]

        # db1에서 아직 안 옮겨진 것 중 가장 오래된(id가 가장 작은) 1개만 조회
        with src.cursor() as cur:
            cur.execute(
                """
                SELECT id, name, created_at
                FROM items
                WHERE id > %s
                ORDER BY id
                LIMIT 1;
                """,
                (last_synced_id,),
            )
            row = cur.fetchone()

        if row is None:
            print("[동기화 대상 없음] 옮길 새 데이터가 없습니다.")
            return 0

        with dst.cursor() as cur:
            cur.execute(
                """
                INSERT INTO items (id, name, created_at)
                VALUES (%s, %s, %s)
                ON CONFLICT (id) DO NOTHING;
                """,
                row,
            )
        dst.commit()
        print(f"[동기화 완료] id={row[0]} ({row[1]}) 1개 행을 DB2로 옮겼습니다.")
        return 1
    finally:
        src.close()
        dst.close()


def query_table(config, label):
    """db1 또는 db2의 items 테이블 내용을 조회해서 출력한다."""
    conn = psycopg2.connect(**config)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, name, created_at FROM items ORDER BY id;")
            rows = cur.fetchall()

        print(f"\n[{label}] items 테이블 조회 결과 (총 {len(rows)}행)")
        print("-" * 55)
        for row in rows:
            id_, name, created_at = row
            print(f"  {id_:>3} | {name:<8} | {created_at}")
        print("-" * 55)
    finally:
        conn.close()


def run_loop():
    print(f"동기화 프로그램 시작. {SYNC_INTERVAL}초마다 DB1 -> DB2로 복사합니다.")
    wait_for_db(DB1_CONFIG, "DB1")
    wait_for_db(DB2_CONFIG, "DB2")

    while True:
        try:
            sync_once()
        except Exception as e:
            print(f"동기화 중 오류 발생: {e}")
        time.sleep(SYNC_INTERVAL)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="DB1 -> DB2 동기화 프로그램")
    parser.add_argument(
        "--once",
        action="store_true",
        help="자동 대기 루프 없이, 지금 딱 한 번만 동기화를 실행하고 종료합니다.",
    )
    parser.add_argument(
        "--query",
        choices=["db1", "db2"],
        help="db1 또는 db2의 items 테이블 내용을 조회하고 종료합니다.",
    )
    args = parser.parse_args()

    if args.query:
        config = DB1_CONFIG if args.query == "db1" else DB2_CONFIG
        query_table(config, args.query.upper())
    elif args.once:
        wait_for_db(DB1_CONFIG, "DB1")
        wait_for_db(DB2_CONFIG, "DB2")
        sync_once()
    else:
        run_loop()