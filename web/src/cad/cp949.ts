/**
 * CP949(EUC-KR 확장) 인코더.
 *
 * DXF R12 는 유니코드가 아니라 $DWGCODEPAGE 로 지정한 코드페이지로 문자를 읽는다.
 * 국내 AutoCAD 는 ANSI_949 를 쓰므로 실명을 그 바이트로 써야 글자가 안 깨진다.
 *
 * 브라우저에는 인코더가 없고 디코더(TextDecoder 'euc-kr')만 있다.
 * 그래서 2바이트 조합을 한 번 전부 디코딩해 역방향 표를 만들어 쓴다.
 * 표는 최초 1회만 만든다.
 */
let table: Map<string, [number, number]> | null = null

function buildTable(): Map<string, [number, number]> {
  const dec = new TextDecoder('euc-kr')
  const m = new Map<string, [number, number]>()
  const buf = new Uint8Array(2)
  for (let hi = 0x81; hi <= 0xfe; hi++) {
    for (let lo = 0x41; lo <= 0xfe; lo++) {
      buf[0] = hi
      buf[1] = lo
      const ch = dec.decode(buf)
      // 매핑이 없으면 치환문자(U+FFFD)가 나온다. 그런 조합은 버린다.
      if (ch.length === 1 && ch !== '�' && !m.has(ch)) m.set(ch, [hi, lo])
    }
  }
  return m
}

/** 인코딩할 수 없는 글자는 '?' 로 떨어진다. 몇 자가 떨어졌는지 같이 돌려준다. */
export function encodeCp949(s: string): { bytes: Uint8Array<ArrayBuffer>; dropped: number } {
  if (!table) table = buildTable()
  const out: number[] = []
  let dropped = 0
  for (const ch of s) {
    const c = ch.codePointAt(0)!
    if (c < 0x80) {
      out.push(c)
      continue
    }
    const pair = table.get(ch)
    if (pair) {
      out.push(pair[0], pair[1])
    } else {
      out.push(0x3f)
      dropped++
    }
  }
  const bytes = new Uint8Array(new ArrayBuffer(out.length))
  bytes.set(out)
  return { bytes, dropped }
}
