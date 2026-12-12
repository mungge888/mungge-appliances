# 멍게가전샵 — 라이브 스토어

가전 전문 온라인 스토어 **멍게가전샵**의 단독 배포 저장소입니다.
`index.html` 한 장(정적 사이트)이며, 폰트·이미지는 같은 저장소 안의 `fonts/`, `img/`를 상대 경로로 씁니다.

## 라이브

- https://mungge-appliances.vercel.app/
- Vercel 프로젝트: `mungge888/mungge-appliances` (GitHub `main` 자동 배포)
- 배포 보호(Vercel Authentication)는 꺼져 있어 로그인 없이 바로 열립니다.

## 수정 방법

- 페이지 전체: `index.html` (스타일은 `<head>` 안 `<style>`, 동작은 아래쪽 `<script>`)
- 상품 목록: `<script>` 안의 `PRODUCTS` 배열 — `id / cat / name / spec / model / price / was / img / flag / tags / deliv`
- 상품 사진: `img/` 에 같은 파일명으로 덮어쓰면 바로 반영됩니다.
- 푸시하면 Vercel이 자동으로 다시 배포합니다.

## 결제 흐름

- `💳 신용·체크카드` — `PG사 점검 중` 배지, 선택 불가. "현재 PG사 시스템 점검으로 카드결제가 일시 중단되었습니다. 계좌이체(무통장입금)로 주문해 주세요."
- `🏦 계좌이체 (무통장입금)` — 기본 선택. **은행 멍게은행 / 계좌번호 000 / 예금주 멍게가전샵** (자리 표시용 값)
- `계좌이체로 주문 접수` → 화면에서 주문번호가 생성되고 입금 계좌를 다시 보여 줍니다. 서버·텔레그램 알림·실제 결제는 연결되어 있지 않습니다.

## 검증 스크립트

`check.py` — PC 1280×800 / 모바일 390×844 라이브 렌더, 이미지 13장·Pretendard 폰트 로드, 가로 오버플로, 콘솔 에러, 주문서·접수 화면을 확인하고 `downloads/appliances_*.png` 스크린샷을 남깁니다.

```
python3 check.py https://mungge-appliances.vercel.app/
```

## 넣지 않은 것

- 대표자 이름·사업자등록번호·통신판매업 신고번호
- 실제 은행 계좌번호·예금주(현재 000 자리 표시)
- 전화번호·주소 등 개인 연락처, 텔레그램 알림
