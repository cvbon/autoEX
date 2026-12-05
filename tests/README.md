# 테스트

진짜 Supabase 대신 `mock_supabase.js`(가짜 서버)로 로그인·가입·저장·계정 전환을 확인한다.

```bash
# 1) 설정값을 가짜 서버 주소로 바꾼 테스트용 사본 만들기
sed "s#SUPABASE_URL: '[^']*'#SUPABASE_URL: 'http://localhost:3312'#" ../public/index.html > test.html
# 2) 가짜 서버 켜기 (게임 화면도 같이 줌)
HTML=$(pwd)/test.html node mock_supabase.js &
# 3) 브라우저 자동 테스트 (playwright 필요)
python3 flow_accounts.py
```

확인 항목: 비번 6자 미만 거절 · 가입 · 자동 재접속 · 로그아웃 · 같은 브라우저 다른 계정 가입 시 데이터 안 섞임 · 닉네임 중복 거절 · 틀린 비번 거절 · 게스트 · 개발자 메뉴 노출 · localStorage 에 비밀번호 없음
