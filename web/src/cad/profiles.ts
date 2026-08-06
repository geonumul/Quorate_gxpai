import type { LayerKey } from './layers'

/**
 * 사무소마다 레이어명·도곽·블록이 다르다. 그래서 내보내기를 프로파일로 나눈다.
 *
 * 기본값은 neutral 이다. 남의 도곽을 흉내 내지 않고, 우리 내용만 GXP-* 레이어에
 * 1:1 실척 모델공간으로 내보낸다. 상대는 그걸 외부참조(XREF)로 얹으면 된다.
 * 도곽·표제란은 그쪽 것이 그대로 살아 있어야 한다.
 *
 * 상대 표준을 아는 경우에만 매핑 프로파일을 쓴다. 매핑에 없는 항목은
 * GXP-* 이름으로 남기고 내보내기 보고서에 신규 생성으로 적는다. 조용히 남의
 * 레이어에 끼워 넣지 않는다.
 */
export interface ExportProfile {
  id: string
  name: string
  desc: string
  /** 우리 레이어키 → 상대 도면 레이어명 */
  layerMap: Partial<Record<LayerKey, string>>
  /** 블록 이름 접두사. 같은 이름 블록이 상대 도면에 있으면 우리 정의가 조용히 무시된다. */
  blockPrefix: string
  /** 도곽·표제란 포함 여부. XREF 로 얹을 거면 false. */
  includeSheet: boolean
  /**
   * 이 프로파일의 위치.
   *   active   지금 이 프로젝트가 실제로 주고받는 상대. 기본값이 된다
   *   planned  넘어갈 예정. 매핑은 준비돼 있다
   *   neutral  상대를 모를 때 쓰는 안전한 기본
   *   example  다른 사무소가 왔을 때 어떻게 붙이는지 보여주는 예시
   * 기본값을 배열 순서가 아니라 이 값으로 정한다. 순서는 언제든 바뀐다.
   */
  role: 'active' | 'planned' | 'neutral' | 'example'
}

export const ROLE_LABEL: Record<ExportProfile['role'], string> = {
  active: '현재 상대',
  planned: '전환 예정',
  neutral: '표준 미상',
  example: '예시',
}

export const PROFILES: ExportProfile[] = [
  {
    id: 'mas',
    name: 'MAS 표준 매핑',
    desc: '건축 요소를 상대 D-* 레이어로 옮긴다. 생성 주석은 GXP-* 로 남긴다.',
    // 출처: 03_설계사무소_CAD표준/MAS UNIT_working.dwg 의 레이어 143개
    layerMap: {
      wallExt: 'D-WALC',
      wallInt: 'D-WALB',
      door: 'D-DOOR',
      dim: 'D-DIM1',
      textM: 'D-TXTM',
      textS: 'D-TXTS',
      symb: 'D-SYMB',
      hatch: 'D-HATC',
      form: 'D-FORM',
      title: 'D-TITL',
      rev: 'D-REV_xx',
    },
    blockPrefix: 'GXP_',
    includeSheet: false,
    role: 'active',
  },
  {
    id: 'neutral',
    name: '중립 (XREF 오버레이)',
    desc: 'GXP-* 레이어만. 도곽 없음. 상대 도면에 외부참조로 얹는 용도. 기본값.',
    layerMap: {},
    blockPrefix: 'GXP_',
    includeSheet: false,
    role: 'neutral',
  },
  {
    id: 'yegunsa',
    name: '예건사 표준 매핑',
    desc: '실제 발주 도면의 표준. 도면 54장에서 뽑았다. 차압·청정등급 레이어가 따로 있다. MAS 에서 여기로 넘어갈 예정.',
    /*
     * 출처: 0728 추가분/에건사도면 의 DWG 58장 중 변환 성공한 54장 전량 집계
     *      (90_임시작업/dwg변환/census_yegunsa.py · 결과 예건사_표준집계.json)
     *
     * 레이어 이름은 3,065종이 나오지만 여러 도면에 공통으로 쓰이는 골격은 스무 개 남짓이다.
     * 나머지는 도면마다 딸려 들어온 잡동사니라 매핑 대상이 아니다.
     * 아래는 등장 도면수를 기준으로 골랐다. 괄호 안이 그 수다.
     *
     * ★도곽은 매핑하지 않는다. 그쪽은 도곽을 `x-form$0$FOR` 로, 즉 외부참조로 붙인다(24장).
     *   우리가 도곽을 그려 보내면 그쪽 것과 겹친다.
     */
    layerMap: {
      // 벽: 클린룸 판넬벽이 따로 있다. 레이어 이름에 두께가 박혀 있고(내부판넬(50))
      //     우리 실측값 t50 과 일치한다. 두 출처가 맞아떨어졌다.
      wallExt: 'CONC',
      wallInt: '1-판넬벽(내벽)',
      door: 'DOOR', // (12장)
      dim: 'DIM', // (29장)
      textM: '실명', // 실명 전용 레이어가 따로 있다 (11장). 우리 실명표가 여기로 간다
      textS: 'TEX', // (39장) TEXT·TXT 도 있으나 TEX 가 가장 널리 쓰인다
      symb: 'SYM', // (28장)
      hatch: 'HAT', // (11장)
      title: 'TIT', // (18장)
      rev: 'REVERSION_MARK',
      // 우리 생성분 중 대응 레이어가 있는 것은 그쪽 이름으로 보낸다
      gxpPres: '차압', // (5장) 차압 전용 레이어가 실제로 있다
      gxpGrade: 'grade-a', // (2장) 청정등급
    },
    blockPrefix: 'GXP_',
    includeSheet: false,
    role: 'planned',
  },
  {
    id: 'dean',
    name: '더안건축학원 표준 매핑',
    desc: '짧은 이름 체계(WAL · DIM · TEX). MAS 와 규칙이 완전히 다르다.',
    // 출처: 더안건축학원 샘플도면.dwg 의 레이어 45개
    layerMap: {
      wallExt: 'COL',
      wallInt: 'WAL',
      door: 'WID',
      dim: 'DIM',
      textM: 'TEX',
      textS: 'TEXT',
      symb: 'SYM',
      hatch: 'HAT',
      form: 'FORM',
      title: 'TITLE',
    },
    blockPrefix: 'GXP_',
    includeSheet: false,
    role: 'example',
  },
  {
    id: 'fce',
    name: 'F/C/E 접두 표준 매핑',
    desc: '평면 F · 천장 C · 입면 E 접두어 체계. 벽은 굵기 등급으로 1·2·3 을 나눈다.',
    // 출처: CAD자료/00_강의자료_더안건축학원/도면/레이어표준 가이드시트_김민규.dwg (레이어 94개)
    layerMap: {
      wallExt: 'F-WALL1',
      wallInt: 'F-WALL2',
      door: 'F-DOOR',
      dim: 'F-DIM(IN)',
      textM: 'F-TEXT',
      textS: 'F-TEXT',
      symb: 'F-SYM',
      hatch: 'F-HAT',
      rev: 'F-CLOUD',
    },
    blockPrefix: 'GXP_',
    includeSheet: false,
    role: 'example',
  },
  {
    id: 'standalone',
    name: '단독 도면 (도곽 포함)',
    desc: 'A1 · 1:100 도곽과 표제란까지 넣은 완성 도면. 우리 이름으로 낼 때만 쓴다.',
    layerMap: {},
    blockPrefix: 'GXP_',
    includeSheet: true,
    role: 'example',
  },
]

/** 기본으로 고를 프로파일. 배열 순서가 아니라 role 로 정한다. */
export const DEFAULT_PROFILE =
  PROFILES.find((p) => p.role === 'active') ?? PROFILES[0]
