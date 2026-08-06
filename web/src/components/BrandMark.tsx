/**
 * GXPAI 브랜드 마크.
 *
 * ★원본 PNG 를 그대로 쓴다. 벡터로 옮기려던 것을 접었다.
 *   원본이 192×72 라 글자 높이가 40px 밖에 안 된다.
 *   그 해상도에서 윤곽을 촘촘히 따면 가장자리가 우글거리고,
 *   과감히 줄이면 모양이 무너진다. 그 사이에 좋은 값이 없었다.
 *
 * ★원본으로 충분하다
 *   로고는 로그인에서 가로 100px, 상단바에서 53px 로 보인다.
 *   원본이 192px 이니 이미 2배 해상도다. 고화질 화면에서도 선명하다.
 *   애초에 '업스케일' 이 필요한 상황이 아니었다.
 *
 * ★더 큰 로고가 필요해지면
 *   추적하지 말고 원본을 큰 파일로 다시 받는 게 맞다.
 *   작은 그림을 늘리는 방법으로는 어떤 기술을 써도 원본을 못 이긴다.
 */

export const BRAND_INK = '#14434F'
export const BRAND_WORD = '#292625'

/** 원본 로고 비율. 가로를 이 비율로 계산한다. */
const RATIO = 192 / 72

export function BrandLockup({ height = 22 }: { height?: number }) {
  return (
    <img
      src="/logo.png"
      alt="GXPAI"
      width={Math.round(height * RATIO)}
      height={height}
      style={{ display: 'block' }}
      draggable={false}
    />
  )
}

/**
 * 마크만 쓰고 싶을 때. 원본 왼쪽 약 33% 가 마크다.
 * 이미지를 잘라 쓰려면 감싸는 상자에서 넘치는 부분을 잘라야 한다.
 */
export function BrandGlyph({ size = 22 }: { size?: number }) {
  // 마크 영역: 원본 좌표로 x 2~62, y 12~58
  const w = (size * 61) / 47
  return (
    <span
      style={{
        display: 'block',
        width: w,
        height: size,
        overflow: 'hidden',
        position: 'relative',
      }}
    >
      <img
        src="/logo.png"
        alt="GXPAI"
        style={{
          position: 'absolute',
          width: (size * 192) / 47,
          height: (size * 72) / 47,
          left: (-size * 2) / 47,
          top: (-size * 12) / 47,
          maxWidth: 'none',
        }}
        draggable={false}
      />
    </span>
  )
}
