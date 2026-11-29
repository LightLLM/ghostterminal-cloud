import { useState } from 'react'
import ResurrectionChamber from './components/ResurrectionChamber'
import TheGhost from './components/terminal/TheGhost'
import SoulScanner from './components/soul-scanner/SoulScanner'
import ResurrectionLab from './components/lab/ResurrectionLab'
import MirrorWorld from './components/mirror/MirrorWorld'
import GhostHunter from './components/hunter/GhostHunter'
import VerificationReport from './components/report/VerificationReport'
import NavBar from './components/shared/NavBar'

export type Screen =
  | 'chamber'
  | 'ghost'
  | 'soul'
  | 'lab'
  | 'mirror'
  | 'hunter'
  | 'report'

const SCREENS: { id: Screen; label: string; icon: string }[] = [
  { id: 'chamber', label: 'Resurrection Chamber', icon: '☠' },
  { id: 'ghost',   label: 'The Ghost',             icon: '👻' },
  { id: 'soul',    label: 'Soul Scanner',           icon: '🔍' },
  { id: 'lab',     label: 'Resurrection Lab',       icon: '⚗' },
  { id: 'mirror',  label: 'Mirror World',           icon: '🪞' },
  { id: 'hunter',  label: 'Ghost Hunter',           icon: '🎯' },
  { id: 'report',  label: 'Verification Report',    icon: '📋' },
]

export default function App() {
  const [screen, setScreen] = useState<Screen>('chamber')

  function navigate(next: Screen) {
    setScreen(next)
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', background: 'var(--obsidian)' }}>
      <NavBar screens={SCREENS} current={screen} onNavigate={navigate} />
      <main style={{ flex: 1, overflow: 'auto' }}>
        {screen === 'chamber' && <ResurrectionChamber onNavigate={navigate} />}
        {screen === 'ghost'   && <TheGhost />}
        {screen === 'soul'    && <SoulScanner />}
        {screen === 'lab'     && <ResurrectionLab />}
        {screen === 'mirror'  && <MirrorWorld />}
        {screen === 'hunter'  && <GhostHunter />}
        {screen === 'report'  && <VerificationReport />}
      </main>
    </div>
  )
}
