"use client";

import { cookies } from 'next/headers'
import { redirect } from 'next/navigation'
import { useEffect, useRef, useState } from 'react'
import styles from './login.module.css'

/**
 * Login client component: contiene todo el layout (fondo WebGL + caja de login + botón OAuth).
 * Estar todo en un mismo Client Component garantiza que los CSS modules se apliquen
 * correctamente y no haya problemas de stacking entre componentes separados.
 */
export default async function LoginClient() {
  const cookieStore = await cookies()
  const token = cookieStore.get('cine_access_token')?.value

  if (token) {
    redirect('/')
  }

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleClick = async () => {
    setError(null)
    setLoading(true)
    try {
      const res = await fetch('/users/auth/login-url', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        cache: 'no-store',
      })
      if (!res.ok) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.error || 'Error al iniciar el flujo de autenticacion')
      }
      const data = await res.json()
      const { authorization_url } = data as { authorization_url?: string }
      if (!authorization_url) {
        throw new Error('authorization_url no recibida')
      }
      window.location.href = authorization_url
    } catch (err) {
      console.error('Error iniciando OAuth2:', err)
      setError('Error: ' + (err as Error).message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    const canvasEl = document.getElementById('shader-canvas')
    if (!canvasEl) return
    const canvas = canvasEl as HTMLCanvasElement
    const gl = canvas.getContext('webgl2') || canvas.getContext('webgl')
    if (!gl) return

    const GL = gl as WebGL2RenderingContext

    const VS = `
      attribute vec2 a_position;
      void main() { gl_Position = vec4(a_position, 0.0, 1.0); }
    `

    const FS = `
      precision highp float;
      uniform vec2 u_resolution;
      uniform float u_time;
      uniform vec2 u_mouse;
      uniform float u_hue;
      uniform float u_speed;
      uniform float u_intensity;
      uniform float u_complexity;

      vec3 hsv2rgb(vec3 c) {
        vec4 K = vec4(1.0, 2.0/3.0, 1.0/3.0, 3.0);
        vec3 p = abs(fract(c.xxx + K.xyz) * 6.0 - K.www);
        return c.z * mix(K.xxx, clamp(p - K.xxx, 0.0, 1.0), c.y);
      }
      float random(vec2 st) {
        return fract(sin(dot(st.xy, vec2(12.9898, 78.233))) * 43758.5453123);
      }
      float noise(vec2 st) {
        vec2 i = floor(st); vec2 f = fract(st);
        float a = random(i), b = random(i + vec2(1.0, 0.0));
        float c = random(i + vec2(0.0, 1.0)), d = random(i + vec2(1.0, 1.0));
        vec2 u = f * f * (3.0 - 2.0 * f);
        return mix(a, b, u.x) + (c - a)*u.y*(1.0 - u.x) + (d - b)*u.y*u.x;
      }
      float fbm(vec2 st) {
        float value = 0.0, amplitude = 0.5;
        for (int i = 0; i < 10; i++) {
          if (float(i) >= u_complexity) break;
          value += amplitude * noise(st);
          st *= 2.0; amplitude *= 0.5;
        }
        return value;
      }
      void main() {
        vec2 uv = (gl_FragCoord.xy * 2.0 - u_resolution.xy) / min(u_resolution.x, u_resolution.y);
        float t = u_time * u_speed * 0.1;
        float mouse_dist = distance(uv, u_mouse);
        float warp = smoothstep(0.5, 0.0, mouse_dist) * 0.5;
        vec2 p = uv * 2.0 + vec2(t, t * 0.5) + warp;
        float noise_pattern = fbm(p);
        float vignette = 1.0 - smoothstep(0.8, 1.5, length(uv));
        float saturation = 0.6 + noise_pattern * 0.4;
        float value = 0.2 + (noise_pattern * 0.8) * u_intensity * vignette;
        vec3 color = hsv2rgb(vec3(u_hue / 360.0, saturation, value));
        gl_FragColor = vec4(color, 1.0);
      }
    `

    function compileShader(src: string, type: number) {
      const s = GL.createShader(type)
      if (!s) return null
      GL.shaderSource(s, src)
      GL.compileShader(s)
      if (!GL.getShaderParameter(s, GL.COMPILE_STATUS)) {
        console.error(GL.getShaderInfoLog(s))
        GL.deleteShader(s)
        return null
      }
      return s
    }

    const vs = compileShader(VS, GL.VERTEX_SHADER)
    const fs = compileShader(FS, GL.FRAGMENT_SHADER)
    if (!vs || !fs) return

    const program = GL.createProgram()
    if (!program) return
    GL.attachShader(program, vs)
    GL.attachShader(program, fs)
    GL.linkProgram(program)
    GL.useProgram(program)

    const buf = GL.createBuffer()
    if (!buf) return
    GL.bindBuffer(GL.ARRAY_BUFFER, buf)
    GL.bufferData(GL.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]), GL.STATIC_DRAW)
    const posLoc = GL.getAttribLocation(program, 'a_position')
    GL.enableVertexAttribArray(posLoc)
    GL.vertexAttribPointer(posLoc, 2, GL.FLOAT, false, 0, 0)

    const uRes = GL.getUniformLocation(program, 'u_resolution')
    const uTime = GL.getUniformLocation(program, 'u_time')
    const uMouse = GL.getUniformLocation(program, 'u_mouse')
    const uHue = GL.getUniformLocation(program, 'u_hue')
    const uSpeed = GL.getUniformLocation(program, 'u_speed')
    const uInt = GL.getUniformLocation(program, 'u_intensity')
    const uComp = GL.getUniformLocation(program, 'u_complexity')

    const params = { hue: 210, speed: 0.4, intensity: 1.2, complexity: 5.0 }
    const mouse = { x: 0.5, y: 0.5 }
    let lastMove = 0
    const onMouseMove = (e: MouseEvent) => {
      const now = performance.now()
      if (now - lastMove < 16) return
      lastMove = now
      const r = canvas.getBoundingClientRect()
      mouse.x = ((e.clientX - r.left) / r.width) * 2 - 1
      mouse.y = -(((e.clientY - r.top) / r.height) * 2 - 1)
    }
    window.addEventListener('mousemove', onMouseMove)

    const startTime = performance.now()
    function render() {
      const w = canvas.clientWidth
      const h = canvas.clientHeight
      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w
        canvas.height = h
        GL.viewport(0, 0, w, h)
      }
      if (uRes) GL.uniform2f(uRes, w, h)
      if (uTime) GL.uniform1f(uTime, (performance.now() - startTime) * 0.001)
      if (uMouse) GL.uniform2f(uMouse, mouse.x, mouse.y)
      if (uHue) GL.uniform1f(uHue, params.hue)
      if (uSpeed) GL.uniform1f(uSpeed, params.speed)
      if (uInt) GL.uniform1f(uInt, params.intensity)
      if (uComp) GL.uniform1f(uComp, params.complexity)
      GL.drawArrays(GL.TRIANGLES, 0, 6)
      requestAnimationFrame(render)
    }
    render()

    return () => {
      window.removeEventListener('mousemove', onMouseMove)
    }
  }, [])

  return (
    <div className={styles.loginRoot}>
      {/* Fondo WebGL: ocupa todo el root, detrás de la caja de login */}
      <canvas
        id="shader-canvas"
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          width: '100%',
          height: '100%',
          zIndex: 0,
          pointerEvents: 'none',
          display: 'block',
        }}
      />

      {/* Caja de login: delante del fondo */}
      <div className={styles.loginBox} id="login-container">
        {/* Logo */}
        <div className={styles.loginLogo}>
          <svg width="36" height="36" viewBox="0 0 24 24" fill="none">
            <circle cx="12" cy="12" r="10" stroke="#C9A84C" strokeWidth="1.2" />
            <polygon points="10,8 16,12 10,16" fill="#C9A84C" />
          </svg>
        </div>

        {/* Titulo */}
        <h2 className={`${styles.loginTitle} font-playfair`}>
          Cine<span>Platform</span>
        </h2>
        <p className={styles.loginSubtitle}>Streaming Premium</p>
        <div className={styles.loginDivider} />

        {/* Boton OAuth (estilo legacy: dorado, texto negro, mayusculas) */}
        <button
          type="button"
          id="oauth-login-btn"
          className={styles.loginOauthBtn}
          disabled={loading}
          onClick={handleClick}
        >
          {loading ? 'Redirigiendo a OAuth2...' : 'Iniciar sesion'}
        </button>

        {error && <p className={styles.loginError}>{error}</p>}

        <p className={styles.loginInfoText}>
          Accede con tu cuenta OAuth2 segura
        </p>
      </div>
    </div>
  )
}
