/**
 * TCGen v2.0 — 역할별 테스트 계정 딕셔너리
 * 출처: IPAZON_연차료연동 개발_기획테스트계정_정리.xlsx
 *
 * WZ 공통 비밀번호: uiop7890*
 * 환경변수 TEST_PASSWORD 로 override 가능
 */

const pw = process.env.TEST_PASSWORD ?? 'uiop7890*';

export const TEST_ACCOUNTS = {
  // ── 지식재산권팀 ──────────────────────────────────────────
  /** 관리자(전체권한) — 시스템 관리자, 마스터권한 전체 */
  관리자: { id: 'mnm003', password: pw, role: '관리자(전체권한)', name: '김관리', group: '지식재산권팀' },

  // ── 출원파트 ──────────────────────────────────────────────
  /** 출원일반 — 기본 계정, 대부분의 TC 사전조건 */
  출원일반: { id: 'test_01', password: pw, role: '출원일반', name: '이출원', group: '출원파트' },
  /** 출원리더 — 마스터권한 그룹, MY+그룹 열람 */
  출원리더: { id: 'test_07', password: pw, role: '출원리더', name: '송출리', group: '출원파트' },

  // ── 분쟁파트 ──────────────────────────────────────────────
  분쟁일반: { id: 'test_08', password: pw, role: '분쟁일반', name: '윤분쟁', group: '분쟁파트' },
  분쟁리더: { id: 'test_09', password: pw, role: '분쟁리더', name: '한분리', group: '분쟁파트' },

  // ── 분석거래파트 ──────────────────────────────────────────
  분석일반: { id: 'test_10', password: pw, role: '분석일반', name: '서분석', group: '분석거래파트' },
  분석리더: { id: 'test_11', password: pw, role: '분석리더', name: '임분리', group: '분석거래파트' },
  거래리더: { id: 'test_12', password: pw, role: '거래리더', name: '조거리', group: '분석거래파트' },

  // ── 협력파트 ──────────────────────────────────────────────
  /** 협력일반 — IZ 열람전용 Case C */
  협력일반: { id: 'test_05', password: pw, role: '협력일반', name: '정협력', group: '협력파트' },
  /** 협력일반A — Case B 동일그룹 페어 (test_15와 같은 그룹) */
  협력일반_페어A: { id: 'test_14', password: pw, role: '협력일반A', name: '오협일A', group: '협력파트' },
  /** 협력일반B — Case B 동일그룹 페어 (test_14와 같은 그룹) */
  협력일반_페어B: { id: 'test_15', password: pw, role: '협력일반B', name: '류협일B', group: '협력파트' },
  협력리더: { id: 'test_16', password: pw, role: '협력리더', name: '장협리', group: '협력파트' },

  // ── 선행기술연구소 ────────────────────────────────────────
  /** 발명일반 — IZ 메뉴 접근 불가 (Case D) */
  발명일반: { id: 'test_03', password: pw, role: '발명일반', name: '최발명', group: '선행기술연구소' },
  발명리더: { id: 'test_06', password: pw, role: '발명리더', name: '강발리', group: '선행기술연구소' },

  // ── 경영지원팀 ────────────────────────────────────────────
  /** 비용일반 — IZ 비용 처리 권한 (열람전용 Case C) */
  비용일반: { id: 'test_02', password: pw, role: '비용일반', name: '박비용', group: '경영지원팀' },
  /** 평가일반 — IZ 메뉴 접근 불가 (Case D) */
  평가일반: { id: 'test_13', password: pw, role: '평가일반', name: '배평가', group: '경영지원팀' },
  /** 연차일반A — 연차 처리 담당자, test_18과 동일그룹 페어 */
  연차일반A: { id: 'test_17', password: pw, role: '연차일반A', name: '문연일A', group: '경영지원팀' },
  /** 연차일반B — 연차 처리 담당자, test_17과 동일그룹 페어 */
  연차일반B: { id: 'test_18', password: pw, role: '연차일반B', name: '신연일B', group: '경영지원팀' },

  // ── 외부 협력사 ───────────────────────────────────────────
  /** 협력일반_외부 — 외부 협력사, 본인 TASK 외 접근 제한 (Case B) */
  협력일반_외부: { id: 'test_04', password: pw, role: '협력사', name: '(주)특허법인A', group: '(주)특허법률사무소' },
} as const;

export type AccountKey = keyof typeof TEST_ACCOUNTS;
export type Account = (typeof TEST_ACCOUNTS)[AccountKey];

/**
 * WF 연차료서비스 계정
 * Front: 이메일 인증 방식 → Playwright 자동화 어려움 (수동 처리 필요)
 */
export const WF_ACCOUNTS = {
  /** 연차료서비스 프론트 — 이메일 인증번호 방식 (자동화 불가, 수동 확인) */
  front: { id: 'imdohee11@wips.co.kr', authType: 'email-otp', note: '이메일 인증번호 로그인' },
  /** 연차료서비스 Admin */
  admin: { id: '2025043', password: '율무2016!', note: '그룹웨어 계정 연동' },
} as const;

/**
 * Mock API 응답 경로 상수
 * WIPSFee 연동 Mock 사용 시 playwright route intercept에서 활용
 */
export const MOCK_PATHS = {
  /** 리마인더 회신 — 모든 연차 미이용 */
  wipsReminderAllUnused: '/api/wipsfee/reminder/reply',

  /** 청구발송 완료 콜백 */
  wipsBillingSent: '/api/wipsfee/billing/sent',

  /** 입금 완료 콜백 */
  wipsPaymentComplete: '/api/wipsfee/payment/complete',
} as const;
