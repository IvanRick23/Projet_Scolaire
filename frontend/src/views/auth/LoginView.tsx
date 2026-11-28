import { useState, type FormEvent } from 'react'
import { Eye, EyeOff, ArrowRight, TriangleAlert, ShieldCheck } from 'lucide-react'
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
    <div className="flex min-h-[calc(100vh-80px)] items-center justify-center px-4">
      <div className="w-full max-w-[420px]">
        {/* En-tête professionnel */}
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-[12px] bg-[var(--accent)] text-white shadow-sm">
            <ShieldCheck size={24} />
          </div>
          <h1 className="text-[24px] font-semibold tracking-[-0.5px] text-[var(--text)]">
            SchoolLogs Passage
          </h1>
          <p className="mt-2 text-[14px] text-[var(--text-2)]">
            Portail de contrôle d'accès et de suivi scolaire
          </p>
        </div>

        {/* Carte de connexion */}
        <section className="card p-7 shadow-sm">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-[14px] font-medium text-[var(--text)] mb-1.5">
                Identifiant
              </label>
              <input
                required
                autoComplete="username"
                value={identifiant}
                onChange={(e) => setIdentifiant(e.target.value)}
                placeholder="Identifiant utilisateur"
                className="w-full rounded-[var(--radius)] border border-[var(--border)] bg-white px-3.5 text-[15px] text-[var(--text)] transition-colors focus:border-[var(--accent)] focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-[14px] font-medium text-[var(--text)] mb-1.5">
                Mot de passe
              </label>
              <div className="relative flex rounded-[var(--radius)] border border-[var(--border)] bg-white transition-colors focus-within:border-[var(--accent)]">
                <input
                  required
                  autoComplete="current-password"
                  type={showPassword ? 'text' : 'password'}
                  value={motDePasse}
                  onChange={(e) => setMotDePasse(e.target.value)}
                  placeholder="••••••••"
                  className="min-w-0 flex-1 bg-transparent px-3.5 text-[15px] text-[var(--text)] focus:outline-none"
                />
                <button
                  type="button"
                  tabIndex={-1}
                  className="flex h-11 w-11 items-center justify-center text-[var(--text-2)] hover:text-[var(--text)] transition-colors"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label={showPassword ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </div>

            {errorMsg && (
              <div
                role="alert"
                className="flex items-center gap-2 rounded-[var(--radius)] bg-[var(--danger-bg)] p-3 text-[14px] text-[var(--danger)]"
              >
                <TriangleAlert size={16} className="shrink-0" />
                <span>{errorMsg}</span>
              </div>
            )}

            <Button
              primary
              className="w-full mt-2"
              type="submit"
              disabled={loading}
            >
              {loading ? 'Connexion en cours…' : 'Accéder à mon espace'}
              <ArrowRight size={16} />
            </Button>
          </form>
        </section>

        {/* Footer discret */}
        <p className="mt-8 text-center text-[12px] text-[var(--text-2)]">
          Système sécurisé d'émargement · Afric'Éduc SchoolLogs
        </p>
      </div>
    </div>
  )
}
