/**
 * ViewCube 와 탐색 막대.
 *
 * ★도면 영역 오른쪽 위에 늘 떠 있는 두 가지다.
 *   없으면 화면이 휑하고, 오토캐드를 쓰던 사람은 여기를 먼저 쳐다본다.
 *
 * ★우리는 2D 평면도만 다룬다.
 *   그래서 ViewCube 를 3D 로 돌리지 않는다. 돌려 봐야 볼 게 없다.
 *   대신 **평면도 고정**이라는 사실을 그림으로 알리고, 누르면 범위 줌이 되게 한다.
 *   3D 처럼 보이게 해 놓고 눌러도 아무 일이 없으면 그게 더 나쁘다.
 */

const nb = (d: string) => (
  <svg viewBox="0 0 20 20" width={17} height={17} fill="none" stroke="currentColor" strokeWidth={1.4}>
    <path d={d} />
  </svg>
)

export function NavBar({
  onZoomExtents,
  onZoomIn,
  onZoomOut,
  onPan,
}: {
  onZoomExtents: () => void
  onZoomIn: () => void
  onZoomOut: () => void
  onPan: () => void
}) {
  return (
    <>
      <div className="viewcube" title="평면도 (2D 도면이라 시점은 고정이다). 누르면 범위 줌">
        <button onClick={onZoomExtents}>
          <svg viewBox="0 0 64 64" width={54} height={54}>
            {/* 윗면만 있는 정육면체. 평면도를 내려다보는 상태를 그린 것이다. */}
            <path d="M32 10 L56 22 L32 34 L8 22 Z" fill="#3f454e" stroke="#6b7480" strokeWidth={1.2} />
            <path d="M8 22 L8 40 L32 52 L32 34 Z" fill="#31363d" stroke="#6b7480" strokeWidth={1.2} />
            <path d="M56 22 L56 40 L32 52 L32 34 Z" fill="#282c32" stroke="#6b7480" strokeWidth={1.2} />
            <text x={32} y={25} textAnchor="middle" fontSize={9} fill="#cfd4da">
              평면
            </text>
          </svg>
        </button>
        <div className="viewcube-n">N</div>
      </div>

      <div className="navbar">
        <button title="전체 탐색 (범위 줌)" onClick={onZoomExtents}>
          {nb('M3 7V3h4M17 3h-4M17 13v4h-4M3 13v4h4M7 7h6v6H7z')}
        </button>
        <button title="초점이동 (가운데 버튼 끌기)" onClick={onPan}>
          {nb('M10 3v14M3 10h14M10 3L8 6M10 3l2 3M10 17l-2-3M10 17l2-3M3 10l3-2M3 10l3 2M17 10l-3-2M17 10l-3 2')}
        </button>
        <button title="확대" onClick={onZoomIn}>
          {nb('M9 4a5 5 0 1 0 0 10A5 5 0 1 0 9 4M13 13l4 4M9 6.5v5M6.5 9h5')}
        </button>
        <button title="축소" onClick={onZoomOut}>
          {nb('M9 4a5 5 0 1 0 0 10A5 5 0 1 0 9 4M13 13l4 4M6.5 9h5')}
        </button>
      </div>
    </>
  )
}

// UCS 아이콘은 여기 두지 않는다. 도면 좌표를 따라가야 해서 캔버스 SVG 안에 있다.
