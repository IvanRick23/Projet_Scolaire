import { useState, type FormEvent } from 'react'
import { Eye, EyeOff, ArrowRight, TriangleAlert } from 'lucide-react'
import { Button } from '@/components/ui/common'
import { authApi } from '@/api/client'
import type { User } from '@/types'

export function LoginView({ onLoginSuccess }: { onLoginSuccess: (user: User) => void }) {
  const [identifiant, setIdentifiant] = useState('')
  const [motDePasse, setMotDePasse] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [errorMsg, setErrorMsg] = useState('')

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setLoading(true)
    setErrorMsg('')

    try {
      const res = await authApi.login(identifiant, motDePasse)
      onLoginSuccess(res.user as User)
    } catch (err: any) {
      setErrorMsg(err.message || 'Identifiant ou mot de passe incorrect.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mx-auto max-w-[440px] pt-12">
      <section className="card p-6">
        <div className="mb-8 flex items-center gap-2.5">
          <span className="h-5 w-5 rounded-[6px] bg-[var(--accent)]" />
          <h1 className="text-2xl font-bold">SchoolLogs — Passage</h1>
        </div>

        <p className="mb-6 text-sm text-[var(--text-2)]">
          Connectez-vous pour accéder à votre espace (Responsable, Agent de portail ou Parent).
        </p>

        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label className="block text-sm font-medium mb-1">Identifiant</label>
            <input
              required
              autoComplete="username"
              value={identifiant}
              onChange={(e) => setIdentifiant(e.target.value)}
              placeholder="ex: responsable1, agent1, parentA"
              className="min-h-12 w-full rounded-[10px] border border-[var(--border)] px-3 text-sm focus:outline-none focus:border-[var(--accent)]"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-1">Mot de passe</label>
            <div className="relative flex rounded-[10px] border border-[var(--border)] focus-within:border-[var(--accent)]">
              <input
                required
                autoComplete="current-password"
                type={showPassword ? 'text' : 'password'}
                value={motDePasse}
                onChange={(e) => setMotDePasse(e.target.value)}
                placeholder="Votre mot de passe"
                className="min-h-12 min-w-0 flex-1 rounded-[10px] px-3 text-sm focus:outline-none"
              />
              <button
                type="button"
                className="flex h-12 w-12 items-center justify-center text-[var(--text-2)] hover:text-[var(--text)]"
                onClick={() => setShowPassword(!showPassword)}
                aria-label={showPassword ? 'Masquer' : 'Afficher'}
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>

          {errorMsg && (
            <div role="alert" className="flex items-center gap-2 rounded-[10px] bg-[var(--danger-bg)] p-3 text-sm text-[var(--danger)]">
              <TriangleAlert size={16} className="shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          <Button primary className="w-full mt-2" type="submit" disabled={loading}>
            {loading ? 'Connexion en cours…' : 'Se connecter'}
            <ArrowRight size={18} />
          </Button>

          <div className="mt-6 border-t border-[var(--border)] pt-4 text-xs text-[var(--text-2)] leading-5">
            <p className="font-semibold text-[var(--text)] mb-1">Comptes de test configurés :</p>
            <p>• <strong>responsable1</strong> / MotDePasse123!</p>
            <p>• <strong>agent1</strong> / MotDePasse123!</p>
            <p>• <strong>parentA</strong> / MotDePasse123!</p>
          </div>
        </form>
      </section>
    </div>
  )
}
