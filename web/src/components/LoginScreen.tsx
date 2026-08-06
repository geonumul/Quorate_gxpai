import { useEffect, useRef, useState } from 'react'
import { BrandLockup } from './BrandMark'

interface Props {
  onEnter: () => void
}

/**
 * 관리자 로그인.
 *
 * ★프로토타입용 게이트다. 실제 인증이 아니다.
 *   값이 브라우저 번들에 그대로 들어가므로 진짜 계정은 절대 여기 두면 안 된다.
 *
 * ★있는 것만 넣는다
 *   실제 서비스 로그인에는 SSO·소셜 로그인 단추가 흔하지만, 붙기 전까지는 두지 않는다.
 *   눌러도 아무 일 없는 단추는 없느니만 못하다.
 *   대신 진짜 동작하는 것들로 채웠다. 아이디 저장, 비밀번호 보기, Caps Lock 알림.
 */
const ADMIN_ID = 'admin'
const ADMIN_PW = 'gxpai2026'
const SAVED_ID_KEY = 'gxpai.login.id'

export function LoginScreen({ onEnter }: Props) {
  const [id, setId] = useState('')
  const [pw, setPw] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const [showPw, setShowPw] = useState(false)
  const [caps, setCaps] = useState(false)
  const [remember, setRemember] = useState(false)
  const idRef = useRef<HTMLInputElement>(null)
  const pwRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    try {
      const saved = localStorage.getItem(SAVED_ID_KEY)
      if (saved) {
        setId(saved)
        setRemember(true)
        // 아이디가 이미 있으면 커서를 비밀번호로 보낸다. 그래야 저장한 뜻이 산다.
        setTimeout(() => pwRef.current?.focus(), 0)
        return
      }
    } catch {
      // 비공개 모드 등에서 막힐 수 있다. 빈 칸으로 시작한다.
    }
    idRef.current?.focus()
  }, [])

  const submit = (e: React.FormEvent) => {
    e.preventDefault()
    if (busy) return
    setBusy(true)
    setErr('')
    // 서버가 붙으면 여기가 요청 자리다. 지금은 화면 흐름만 맞춘다.
    setTimeout(() => {
      if (id.trim() === ADMIN_ID && pw === ADMIN_PW) {
        try {
          if (remember) localStorage.setItem(SAVED_ID_KEY, id.trim())
          else localStorage.removeItem(SAVED_ID_KEY)
        } catch {
          // 저장 못 해도 로그인은 되어야 한다
        }
        onEnter()
        return
      }
      setBusy(false)
      setErr('아이디 또는 비밀번호가 맞지 않습니다')
      setPw('')
      pwRef.current?.focus()
    }, 240)
  }

  return (
    <div className="login">
      <form className="login-card" onSubmit={submit} noValidate>
        <div className="login-logo">
          <BrandLockup height={34} />
        </div>

        {/* 회사 홈페이지 문구 그대로. 여기서 새로 지어내면 브랜드가 갈린다. */}
        <p className="login-motto">규제와 설계를 잇는 신뢰의 기술</p>

        <div className="fld">
          <label htmlFor="lg-id">아이디</label>
          <div className="inp">
            <input
              id="lg-id"
              ref={idRef}
              value={id}
              onChange={(e) => {
                setId(e.target.value)
                setErr('')
              }}
              placeholder="아이디를 입력하세요"
              autoComplete="username"
              spellCheck={false}
            />
          </div>
        </div>

        <div className="fld">
          <label htmlFor="lg-pw">비밀번호</label>
          <div className="inp inp-pw">
            <input
              id="lg-pw"
              ref={pwRef}
              type={showPw ? 'text' : 'password'}
              value={pw}
              onChange={(e) => {
                setPw(e.target.value)
                setErr('')
              }}
              onKeyUp={(e) => setCaps(e.getModifierState?.('CapsLock') ?? false)}
              placeholder="비밀번호를 입력하세요"
              autoComplete="current-password"
            />
            {/* 비밀번호는 가려져 있어 오타를 눈으로 못 잡는다. 그래서 보기 단추가 필요하다. */}
            <button
              type="button"
              className="pw-eye"
              onClick={() => setShowPw((v) => !v)}
              tabIndex={-1}
              aria-label={showPw ? '비밀번호 숨기기' : '비밀번호 보기'}
            >
              {showPw ? '숨김' : '보기'}
            </button>
          </div>
        </div>

        <div className="login-row">
          <label className="login-remember">
            <input
              type="checkbox"
              checked={remember}
              onChange={(e) => setRemember(e.target.checked)}
            />
            아이디 저장
          </label>
          <a
            className="login-ask"
            href="mailto:sub@quorate.tech?subject=GXPAI%20비밀번호%20재설정"
          >
            비밀번호를 잊으셨나요?
          </a>
        </div>

        {/*
          자리를 미리 잡아 둔다.
          메시지가 뜰 때 단추가 아래로 밀리면 그 순간 화면이 싸구려로 보인다.
        */}
        <p className={`login-msg${err ? ' err' : caps ? ' warn' : ''}`}>
          {err || (caps ? 'Caps Lock 이 켜져 있습니다' : '')}
        </p>

        <button className="btn btn-primary btn-full" type="submit" disabled={busy}>
          {busy ? <span className="login-spin" aria-hidden /> : '로그인'}
        </button>

        <div className="login-bottom">
          <span>계정이 필요하신가요?</span>
          <a href="mailto:sub@quorate.tech?subject=GXPAI%20계정%20문의">계정 문의</a>
        </div>
      </form>

      {/*
        카드 밖. 화면 아래에 조용히 둔다.
        ★가운뎃점으로 이어 붙이면 그냥 글자 나열이다.
          회사명은 또렷하게, 공급 표기는 작은 대문자로 자간을 벌려 둔다.
          같은 내용인데 둘의 역할이 눈에 갈린다. 이게 활자로 낼 수 있는 격식이다.
      */}
      <p className="login-copy">
        <span className="lc-brand">㈜ GXPAI</span>
        <span className="lc-div" aria-hidden />
        <span className="lc-by">Powered by</span>
        <img className="lc-logo" src="/quorate.png" alt="QUORATE" />
      </p>
    </div>
  )
}
