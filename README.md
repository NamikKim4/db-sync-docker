# DB1 → DB2 동기화 실습

컨테이너 3개가 하나의 도커 네트워크 안에서 서로 통신하는 구조야.

- **db1** — PostgreSQL. 시작하자마자 `items` 테이블에 샘플 데이터(과일 5개) 자동 생성
- **db2** — PostgreSQL. 처음엔 비어있음 (동기화 대상)
- **sync-app** — 파이썬 프로그램. 10초마다 db1의 데이터를 읽어서 db2에 복사

컨테이너끼리는 `db1`, `db2`라는 이름으로 서로를 찾아. 컨테이너가 3개나 되니까 이번엔 `docker run`을 3번 따로 치는 대신, `docker-compose.yml` 파일 하나로 한 번에 관리해.

## 1. 폴더 이동

```
cd "C:\Users\lifen\Desktop\docker practice\db-sync"
```

## 2. 전체 실행 (빌드 + 3개 컨테이너 동시 실행)

```
docker compose up --build
```

터미널에 db1, db2, sync-app 로그가 섞여서 출력돼. `[동기화 완료] ...` 로그가 10초마다 뜨면 정상 작동 중인 거야.

## 3. 데이터 확인 (새 터미널 창에서)

db1(원본) 확인:
```
docker exec -it db1 psql -U user -d sourcedb -c "SELECT * FROM items;"
```

db2(복사본) 확인:
```
docker exec -it db2 psql -U user -d targetdb -c "SELECT * FROM items;"
```

처음엔 db2가 비어있다가, 10초 이내에 db1과 똑같은 5개 행이 채워지는 걸 볼 수 있어.

## 4. 직접 실험해보기

db1에 새 데이터를 하나 넣어봐.
```
docker exec -it db1 psql -U user -d sourcedb -c "INSERT INTO items (name) VALUES ('멜론');"
```
10초 안에 db2에도 '멜론'이 나타나면 동기화가 실시간으로 작동하는 거야.

## 5. 종료

```
docker compose down
```

데이터까지 완전히 초기화하고 싶으면:
```
docker compose down -v
```

## 알아두면 좋은 점

- `depends_on`은 "먼저 켜져라"는 순서만 보장하고, DB가 완전히 준비될 때까지 기다려주진 않아. 그래서 파이썬 코드 안에 재시도 로직(`wait_for_db`)을 넣어뒀어. 실무에서도 흔한 패턴이야.
- 컨테이너 안에서는 `db1`, `db2`라는 이름으로 접속하지만, 네 PC(호스트)에서 직접 접속하려면 `localhost:5433`(db1), `localhost:5434`(db2)를 써야 해. 이 둘은 서로 다른 통로야.
