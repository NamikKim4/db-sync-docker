-- db1(소스 DB)이 처음 켜질 때 자동으로 실행되는 초기화 스크립트
CREATE TABLE IF NOT EXISTS items (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

INSERT INTO items (name) VALUES
  ('사과'), ('바나나'), ('포도'), ('수박'), ('딸기');
